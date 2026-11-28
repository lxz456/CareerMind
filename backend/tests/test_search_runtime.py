"""Startup readiness and safe CPU-quantization fallback, without downloading weights."""
import unittest
from unittest.mock import Mock, MagicMock, patch

import torch

from app.config import get_settings
from app.llm import reranker
from app.services import search_runtime


class SearchWarmupTests(unittest.IsolatedAsyncioTestCase):
    async def test_disabled_preload_does_not_initialize_models_or_clients(self):
        with patch.object(get_settings(), 'KNOWLEDGE_STARTUP_PRELOAD', False), \
             patch.object(search_runtime, '_prepare_sync') as prepare:
            result = await search_runtime.prepare_search_runtime()
        self.assertEqual(result['status'], 'disabled')
        prepare.assert_not_called()

    async def test_startup_waits_for_preload_and_does_not_send_a_paid_embedding_request(self):
        client = Mock()
        with patch.object(get_settings(), 'KNOWLEDGE_STARTUP_PRELOAD', True), \
             patch.object(search_runtime, 'search_terms', return_value=['缓存']) as tokens, \
             patch.object(search_runtime, 'get_vector_store', return_value=object()) as store, \
             patch.object(search_runtime, '_get_embedding_client', return_value=client), \
             patch.object(search_runtime, 'warmup_reranker', return_value={'loaded':True,'device':'cpu','precision':'int8'}) as warm:
            result = await search_runtime.prepare_search_runtime()
        self.assertEqual(result['status'], 'ready')
        self.assertEqual(result['reranker']['precision'], 'int8')
        self.assertTrue(all(stage['ready'] for stage in result['stages'].values()))
        tokens.assert_called_once()
        store.assert_called_once()
        warm.assert_called_once()
        client.embeddings.create.assert_not_called()

    async def test_one_unavailable_component_does_not_hide_other_preload_results(self):
        with patch.object(get_settings(), 'KNOWLEDGE_STARTUP_PRELOAD', True), \
             patch.object(search_runtime, 'search_terms', return_value=['缓存']), \
             patch.object(search_runtime, 'get_vector_store', side_effect=RuntimeError('unavailable')), \
             patch.object(search_runtime, '_get_embedding_client', return_value=object()), \
             patch.object(search_runtime, 'warmup_reranker', return_value={'loaded':True,'precision':'fp32'}):
            result = await search_runtime.prepare_search_runtime()
        self.assertEqual(result['status'], 'partial')
        self.assertFalse(result['stages']['vector_store']['ready'])
        self.assertTrue(result['stages']['reranker']['ready'])

    async def test_missing_local_model_is_not_downloaded_during_startup(self):
        folder = MagicMock()
        folder.__truediv__.return_value.is_file.return_value = False
        with patch.object(reranker, '_resolve_path', return_value=folder), \
             patch.object(reranker, '_compute_serialized') as compute:
            result = reranker.warmup_reranker()
        self.assertEqual(result, {'loaded':False,'reason':'local_model_missing'})
        compute.assert_not_called()


class QuantizationFallbackTests(unittest.TestCase):
    def test_failed_inplace_quantization_reloads_pristine_fp32(self):
        damaged, clean = Mock(), Mock()
        with patch.multiple(reranker, _model=None, _tokenizer=None, _device=None, _precision='unloaded'), \
             patch.object(get_settings(), 'BGE_RERANK_DEVICE', 'cpu'), \
             patch.object(get_settings(), 'BGE_RERANK_CPU_INT8', True), \
             patch('transformers.AutoTokenizer.from_pretrained', return_value=Mock()), \
             patch('transformers.AutoModelForSequenceClassification.from_pretrained', side_effect=[damaged,clean]) as load, \
             patch.object(reranker, '_quantize_cpu_model', side_effect=RuntimeError('unsupported')):
            _, result, device = reranker._load_reranker()
            self.assertIs(result, clean)
            self.assertEqual(device, 'cpu')
            self.assertEqual(reranker.runtime_info()['precision'], 'fp32')
            reranker._load_reranker()
            self.assertEqual(load.call_count, 2)

    def test_nonfinite_quantized_forward_is_not_published(self):
        original, quantized, clean = Mock(), Mock(), Mock()
        quantized.return_value.logits = torch.tensor([float('nan')])
        tokenizer = Mock(return_value={})
        with patch.multiple(reranker, _model=None, _tokenizer=None, _device=None, _precision='unloaded'), \
             patch.object(get_settings(), 'BGE_RERANK_DEVICE', 'cpu'), \
             patch.object(get_settings(), 'BGE_RERANK_CPU_INT8', True), \
             patch('transformers.AutoTokenizer.from_pretrained', return_value=tokenizer), \
             patch('transformers.AutoModelForSequenceClassification.from_pretrained', side_effect=[original,clean]), \
             patch.object(reranker, '_quantize_cpu_model', return_value=quantized):
            _, result, _ = reranker._load_reranker()
            self.assertIs(result, clean)
            self.assertEqual(reranker.runtime_info()['precision'], 'fp32')

    def test_cuda_model_does_not_enter_cpu_quantization(self):
        with patch.multiple(reranker, _model=None, _tokenizer=None, _device=None, _precision='unloaded'), \
             patch.object(get_settings(), 'BGE_RERANK_DEVICE', 'auto'), \
             patch.object(get_settings(), 'BGE_RERANK_CPU_INT8', True), \
             patch('torch.cuda.is_available', return_value=True), \
             patch('transformers.AutoTokenizer.from_pretrained', return_value=Mock()), \
             patch('transformers.AutoModelForSequenceClassification.from_pretrained', return_value=Mock()), \
             patch.object(reranker, '_quantize_cpu_model') as quantize:
            _, _, device = reranker._load_reranker()
            self.assertEqual(device, 'cuda')
            quantize.assert_not_called()

    def test_quantization_option_is_part_of_the_inference_cache_key(self):
        with patch.object(get_settings(), 'BGE_RERANK_CPU_INT8', False):
            fp32_key = reranker._model_cache_key()
        with patch.object(get_settings(), 'BGE_RERANK_CPU_INT8', True):
            int8_key = reranker._model_cache_key()
        self.assertNotEqual(fp32_key, int8_key)


if __name__ == '__main__':
    unittest.main()
