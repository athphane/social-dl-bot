import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from pyrogram.types import InputMediaPhoto, InputMediaVideo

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

    async def test_mixed_album_replays_in_source_order(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = [str(Path(directory, name)) for name in ("first.mp4", "second.jpg")]
            for path in paths:
                Path(path).write_bytes(b"media")
            url = "https://www.instagram.com/p/Dgze_DbkoDB"
            result = dict(success=True, title="Album", download_url=url, media_type="album",
                          file_path=paths[0], file_paths=paths)
            client = SimpleNamespace(workdir=directory, me=SimpleNamespace(id=1))
            sent = [SimpleNamespace(id=1, video=SimpleNamespace(file_id="video-id")),
                    SimpleNamespace(id=2, photo=SimpleNamespace(file_id="photo-id"))]
            first = SimpleNamespace(_client=client, chat=SimpleNamespace(id=2), reply_text=AsyncMock(),
                                    reply_media_group=AsyncMock(return_value=sent))
            repeat = SimpleNamespace(_client=client, reply_media_group=AsyncMock())
            with patch("bot.handlers.download_video", return_value=result) as download:
                await process_and_upload(first, url)
                await process_and_upload(repeat, url)
            download.assert_awaited_once()
            for message, sources in ((first, paths), (repeat, ["video-id", "photo-id"])):
                album = message.reply_media_group.await_args.args[0]
                self.assertEqual([type(item) for item in album], [InputMediaVideo, InputMediaPhoto])
                self.assertEqual([item.media for item in album], sources)
                self.assertEqual([item.caption for item in album], ["Album\n" + url, ""])
