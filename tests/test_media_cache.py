import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from bot.handlers import process_and_upload


class MediaCacheTests(unittest.IsolatedAsyncioTestCase):
    async def test_repeat_in_another_chat_uses_file_id(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory, "video.mp4")
            video.write_bytes(b"video")
            url = "https://youtube.com/shorts/example"
            result = dict(success=True, title="Example", file_path=str(video), download_url=url)
            client = SimpleNamespace(workdir=directory, me=SimpleNamespace(id=1))
            sent = SimpleNamespace(id=3, video=SimpleNamespace(file_id="telegram-id"))
            first = SimpleNamespace(_client=client, chat=SimpleNamespace(id=2),
                                    reply_text=AsyncMock(), reply_video=AsyncMock(return_value=sent))
            repeat = SimpleNamespace(_client=client, chat=SimpleNamespace(id=4), reply_video=AsyncMock())
            with patch("bot.handlers.download_video", return_value=result) as download:
                await process_and_upload(first, url)
                await process_and_upload(repeat, url)
            download.assert_awaited_once()
            self.assertEqual(repeat.reply_video.await_args.args, ("telegram-id",))
            self.assertEqual(repeat.reply_video.await_args.kwargs["caption"], "Example\n" + url)
