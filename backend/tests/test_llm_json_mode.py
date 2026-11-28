"""JSON grammar enforcement does not repair scores or invent model content."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from app.llm import llm_client


class JsonModeTests(unittest.IsolatedAsyncioTestCase):
    async def test_json_calls_request_grammar_but_text_calls_do_not(self):
        model = SimpleNamespace(model_name='synthetic', ainvoke=AsyncMock(return_value=SimpleNamespace(content='{"score": 6}', usage_metadata={})))
        with patch.object(llm_client, 'get_llm', return_value=model), \
             patch.object(llm_client.settings, 'LLM_JSON_MODE', True), \
             patch.object(llm_client.settings, 'LLM_ENABLE_THINKING', False):
            self.assertEqual(await llm_client.llm_json_call('评价', '合成回答'), {'score': 6})
            self.assertEqual(model.ainvoke.call_args.kwargs['response_format'], {'type': 'json_object'})
            self.assertIn('JSON', model.ainvoke.call_args.args[0][0].content)
            await llm_client.llm_text_call('评价', '合成回答')
            self.assertNotIn('response_format', model.ainvoke.call_args.kwargs)

    async def test_explicit_opt_out_and_thinking_mode_preserve_provider_compatibility(self):
        model = SimpleNamespace(ainvoke=AsyncMock(return_value=SimpleNamespace(content='{"score": 6}', usage_metadata={})))
        for enabled, thinking in ((False, False), (True, True)):
            with patch.object(llm_client, 'get_llm', return_value=model), \
                 patch.object(llm_client.settings, 'LLM_JSON_MODE', enabled), \
                 patch.object(llm_client.settings, 'LLM_ENABLE_THINKING', thinking):
                await llm_client.llm_json_call('JSON', 'synthetic')
                self.assertNotIn('response_format', model.ainvoke.call_args.kwargs)

    async def test_bad_json_and_arrays_fail_without_fabricating_a_valid_score(self):
        for content, error in (('{"score":6 "comments":"bad"}', json.JSONDecodeError), ('[6]', ValueError)):
            model = SimpleNamespace(ainvoke=AsyncMock(return_value=SimpleNamespace(content=content, usage_metadata={})))
            with patch.object(llm_client, 'get_llm', return_value=model), self.assertRaises(error):
                await llm_client.llm_json_call('JSON', 'synthetic')
            self.assertEqual(model.ainvoke.await_count, 1)
