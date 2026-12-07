#!/usr/bin/env python3
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import responses

from datamuse import Datamuse


class DatamuseTestCase(unittest.TestCase):

    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop('DATAMUSE_API_KEY', None)

        self.http = responses.RequestsMock()
        self.http.start()
        self.addCleanup(self.http.reset)
        self.addCleanup(self.http.stop)

        self.max = 5
        self.api = Datamuse()

    def mock_request(self, endpoint, params, fixture=None, limit=None):
        results = []
        if fixture is not None:
            with (Path(__file__).parent / 'fixtures' / fixture).open() as fixture_file:
                results = json.load(fixture_file)[:limit]
        self.http.get(
            f'https://api.datamuse.com/{endpoint}',
            match=[responses.matchers.query_param_matcher(params)],
            json=results,
        )

    def test_sounds_like(self):
        args = {'sl': 'orange', 'max': self.max}
        self.mock_request('words', args, 'orange.json')
        data = self.api.words(**args)
        self.assertIsInstance(data, list)

    def test_rhymes(self):
        args = {'rel_rhy': 'orange', 'max': self.max}
        self.mock_request('words', args, 'orange.json')
        data = self.api.words(**args)
        self.assertTrue(len(data) <= self.max)

    def test_near_rhymes(self):
        args = {'rel_nry': 'orange', 'max': self.max}
        self.mock_request('words', args, 'orange.json')
        data = self.api.words(**args)
        self.assertTrue(len(data) <= self.max)

    def test_set_max(self):
        self.assertEqual(self.api.max, 100)
        self.api.set_max_default(10)
        self.assertEqual(self.api.max, 10)
        self.mock_request('words', {'ml': 'ringing in the ears', 'max': 10}, 'ringing.json', limit=10)
        data = self.api.words(ml='ringing in the ears')
        self.assertEqual(len(data), 10)

    def test_set_max_error(self):
        with self.assertRaises(ValueError):
            self.api.set_max_default(-2)
            self.api.set_max_default(0)
            self.api.set_max_default(1001)

    def test_suggest(self):
        self.mock_request('sug', {'s': 'por', 'max': 3, 'v': 'es'}, 'por.json')
        response = self.api.suggest(s='por', max_results=3, vocabulary='es')
        assert len(response) == 3
        assert isinstance(response, list)
        assert response[1]['word'] == 'porque'

    def test_explicit_api_key_on_both_endpoints(self):
        os.environ['DATAMUSE_API_KEY'] = 'environment-key'
        api = Datamuse(5, api_key='example+/&=key')
        self.mock_request('words', {'ml': 'ocean', 'max': 5, 'k': 'example+/&=key'})
        self.mock_request('sug', {'s': 'oce', 'max': 2, 'v': 'es', 'k': 'example+/&=key'})
        api.words(ml='ocean')
        api.suggest('oce', max_results=2, vocabulary='es')

    def test_environment_api_key(self):
        os.environ['DATAMUSE_API_KEY'] = 'environment-key'
        self.mock_request('sug', {'s': 'oce', 'k': 'environment-key'})
        Datamuse().suggest('oce')

    def test_words_preserves_explicit_query_key(self):
        api = Datamuse(api_key='client-key')
        self.mock_request('words', {'ml': 'ocean', 'max': 100, 'k': 'query-key'})
        api.words(ml='ocean', k='query-key')


if __name__ == "__main__":
    unittest.main()
