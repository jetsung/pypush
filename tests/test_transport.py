from ipush._transport import RequestsTransport
from ipush._transport import TransportResponse


class TestRequestsTransport:
    def test_request_passes_arguments_through(self, monkeypatch):
        from types import SimpleNamespace

        recorded = {}

        def fake_request(self, method, url, **kwargs):
            recorded['method'] = method
            recorded['url'] = url
            recorded.update(kwargs)
            return SimpleNamespace(status_code=200, content=b'{}', headers={}, url=url)

        monkeypatch.setattr('requests.Session.request', fake_request)
        transport = RequestsTransport()
        response = transport.request(
            'POST',
            'https://api.day.app/push',
            headers={'content-type': 'application/json'},
            data=b'{"a": 1}',
            timeout=5,
            proxies={'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'},
            verify=False,
        )

        assert isinstance(response, TransportResponse)
        assert response.status_code == 200
        assert response.content == b'{}'
        assert recorded['method'] == 'POST'
        assert recorded['url'] == 'https://api.day.app/push'
        assert recorded['headers'] == {'content-type': 'application/json'}
        assert recorded['data'] == b'{"a": 1}'
        assert recorded['timeout'] == 5
        assert recorded['proxies'] == {
            'http': 'http://127.0.0.1:7890',
            'https': 'http://127.0.0.1:7890',
        }
        assert recorded['verify'] is False
