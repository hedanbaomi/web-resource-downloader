"""Exercise progress streams with isolated tasks and simulated downloads."""
import json
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

import downloader
from app import app


class ProgressTest(unittest.TestCase):
    def test_cancel_counts_inflight_result_but_not_queued_work(self):
        def finish(*args, **kwargs):
            downloader.cancel_task("inflight")
            return {"status": "completed", "filename": "one.txt"}

        with patch.dict(downloader._active_tasks, {}, clear=True), TemporaryDirectory() as folder, \
                patch("downloader.download_file", side_effect=finish) as download:
            downloader.batch_download("inflight", [{"url": "one"}, {"url": "two"}], folder, max_workers=1)
            download.assert_called_once()
            response = app.test_client().get("/api/download/progress?task_id=inflight")
            events = [json.loads(line[6:]) for line in response.get_data(as_text=True).splitlines() if line]
            self.assertEqual([event["status"] for event in events], ["completed", "cancelled"])
            self.assertEqual(events[-1]["completed_count"], 1)

    def test_cancel_before_worker_starts(self):
        with patch.dict(downloader._active_tasks, {}, clear=True), TemporaryDirectory() as folder, \
                patch("app.threading") as threads, patch("downloader.download_file") as download:
            client = app.test_client()
            job = client.post("/api/download", json={"resources": [{"url": "one"}], "save_dir": folder})
            task_id = job.get_json()["task_id"]
            client.post("/api/download/cancel", json={"task_id": task_id})
            args = threads.Thread.call_args.kwargs
            args["target"](*args["args"])
            download.assert_not_called()
            self.assertEqual(downloader.get_task_info(task_id)["status"], "cancelled")

    def test_directory_failure_has_terminal_error(self):
        with patch.dict(downloader._active_tasks, {}, clear=True), \
                patch("downloader.os.makedirs", side_effect=OSError("local details")):
            downloader.batch_download("error", [{"url": "one"}], "unused")
            message = app.test_client().get("/api/download/progress?task_id=error").get_data(as_text=True)
            self.assertTrue(json.loads(message[6:])["task_error"])
            self.assertNotIn("local details", message)

    def test_cancelled_stream_ends_and_replays_terminal_counts(self):
        info = dict(status="cancelled", completed=1, failed=1, total=4)
        progress = dict(status="completed", current=1, total=4)
        with patch("app.get_task_info", return_value=info), \
                patch("app.pop_progress", side_effect=[[progress], []]), \
                patch("app.time.sleep", side_effect=AssertionError("terminal stream kept polling")):
            for queued in ([progress], []):
                response = app.test_client().get("/api/download/progress?task_id=fixture")
                self.assertEqual(response.mimetype, "text/event-stream")
                events = [json.loads(line.removeprefix("data: ")) for line in response.get_data(as_text=True).splitlines()
                          if line]
                self.assertEqual(events[:-1], queued)
                self.assertEqual(events[-1], dict(status="cancelled", completed_count=1, failed_count=1,
                                                  total=4, message="下载已取消，1个文件失败"))
