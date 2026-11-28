"""Explicit, one-off local import. Never called automatically on startup."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding='utf-8')
from sqlalchemy.engine import make_url
from app.config import get_settings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--user-id')
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    url = make_url(get_settings().DATABASE_URL)
    if not url.drivername.startswith('sqlite'):
        raise SystemExit('This local maintenance command only supports SQLite.')
    database = Path(url.database).resolve()
    if not database.is_relative_to(root) or not database.is_file():
        raise SystemExit('Database must be an existing file inside this workspace.')
    connection = sqlite3.connect(database)
    users = connection.execute('SELECT id, username FROM users WHERE is_active = 1').fetchall()
    if args.user_id:
        users = [user for user in users if user[0] == args.user_id]
    if len(users) != 1:
        raise SystemExit('Specify --user-id for exactly one active account.')
    user_id, username = users[0]
    questions = connection.execute('SELECT id, category FROM interview_questions').fetchall()
    unknown = {category for _, category in questions} - {'technical', 'behavioral', 'system_design', 'technical_behavioral'}
    if unknown:
        raise SystemExit('Unrecognized legacy categories require review before import.')
    before = connection.execute('SELECT count(*) FROM question_favorites WHERE user_id=?', (user_id,)).fetchone()[0]
    report = {'username': username, 'question_count': len(questions), 'favorites_before': before,
              'legacy_category_mapping': {'system_design': 'technical', 'technical_behavioral': 'technical'},
              'original_categories': {identifier: category for identifier, category in questions},
              'apply': args.apply}
    if args.apply:
        directory = root / 'tmp' / 'knowledge_search_20261127'
        directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup = directory / f'before-favorites-{stamp}.sqlite3'
        with sqlite3.connect(backup) as target:
            connection.backup(target)
        # Supports rerunning the command after the pre-tokenized index migration.
        if connection.execute("SELECT 1 FROM sqlite_master WHERE type='trigger' AND sql LIKE '%knowledge_search_tokens%'").fetchone():
            from app.core.knowledge_text import index_text
            connection.create_function('knowledge_search_tokens', 1, index_text, deterministic=True)
        with connection:
            connection.execute("UPDATE interview_questions SET category='technical' WHERE category IN ('system_design','technical_behavioral')")
            connection.executemany(
                'INSERT OR IGNORE INTO question_favorites(user_id,question_id) VALUES (?,?)',
                [(user_id, identifier) for identifier, _ in questions],
            )
        report.update(backup=str(backup), favorites_after=connection.execute(
            'SELECT count(*) FROM question_favorites WHERE user_id=?', (user_id,)).fetchone()[0])
        (directory / f'favorite-import-{stamp}.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    connection.close()
    print(json.dumps({key: value for key, value in report.items() if key != 'original_categories'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
