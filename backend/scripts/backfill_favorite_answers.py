"""Explicit local backfill: reuse owned interview references, then generate missing ones."""
import argparse
import asyncio
import json
import logging
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding='utf-8')
from sqlalchemy import select
from app.database import async_session
from app.models.user import User
from app.models.knowledge import QuestionFavorite
from app.services.question_answer_service import QuestionAnswerService


async def main(args):
    async with async_session() as db:
        users = (await db.execute(select(User.id).where(User.is_active.is_(True)))).scalars().all()
        if args.user_id:
            users = [value for value in users if value == args.user_id]
        if len(users) != 1:
            raise RuntimeError('Specify one active account using --user-id.')
        user_id = users[0]
        ids = (await db.execute(select(QuestionFavorite.question_id).where(
            QuestionFavorite.user_id == user_id, QuestionFavorite.reference_answer.is_(None),
        ))).scalars().all()
    if not args.apply:
        print(json.dumps({'missing':len(ids),'apply':False}))
        return
    semaphore = asyncio.Semaphore(3)
    async def one(question_id):
        async with semaphore:
            started = time.perf_counter()
            for attempt in range(2):
                try:
                    async with async_session() as db:
                        result = await QuestionAnswerService.ensure_answer(db, user_id, question_id)
                    row = {'question_id':question_id,'ready':bool(result.reference_answer),'source':result.answer_source,
                           'seconds':round(time.perf_counter()-started,2)}
                    break
                except Exception as exc:
                    row = {'question_id':question_id,'ready':False,'error_type':type(exc).__name__}
            print(json.dumps(row),flush=True)
            return row
    rows = await asyncio.gather(*(one(identifier) for identifier in ids))
    directory = Path(__file__).resolve().parents[2] / 'tmp' / 'personal_question_bank_20261127'
    directory.mkdir(parents=True,exist_ok=True)
    (directory/'answer-backfill.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'processed':len(rows),'ready':sum(row['ready'] for row in rows),
                      'restored_from_interview':sum(row.get('source')=='interview' for row in rows),
                      'generated':sum(row.get('source')=='generated' for row in rows)}),flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--user-id')
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    logging.getLogger('app.llm.llm_client').setLevel(logging.CRITICAL)
    asyncio.run(main(args))
