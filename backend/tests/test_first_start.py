"""A fresh checkout starts with no runtime directories or database files."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from sqlalchemy.ext.asyncio import create_async_engine
from app import database


class FirstStartTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_database_parent_is_created_and_business_tables_are_usable(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'new' / 'data' / 'careermind.db'
            url = 'sqlite+aiosqlite:///' + target.as_posix()
            engine = create_async_engine(url)
            try:
                self.assertFalse(target.parent.exists())
                with patch.object(database, 'engine', engine), patch.object(database.settings, 'DATABASE_URL', url):
                    await database.init_db()
                async with engine.connect() as connection:
                    self.assertEqual((await connection.exec_driver_sql('SELECT COUNT(*) FROM users')).scalar(), 0)
                    self.assertEqual((await connection.exec_driver_sql('SELECT COUNT(*) FROM question_favorites')).scalar(), 0)
                self.assertTrue(target.is_file())
            finally:
                await engine.dispose()
