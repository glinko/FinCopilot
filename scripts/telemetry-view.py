#!/usr/bin/env python3
"""One-shot loopback operations view; no proxy, redirect, credentials or exporter."""
import argparse
import json
import math
import urllib.request
from urllib.parse import urlsplit

from prometheus_client.parser import text_string_to_metric_families


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read(url):
    try:
        parsed = urlsplit(url)
        if (parsed.scheme != 'http' or parsed.hostname not in {'127.0.0.1','localhost'}
                or parsed.username or parsed.password or parsed.query or parsed.fragment
                or parsed.path != '/metrics' or not parsed.port):
            raise ValueError
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(url, timeout=2) as response:
            payload = response.read(1048577)
        if len(payload) > 1048576:
            raise ValueError
        attempts, duration, count, health, queues = 0.0, 0.0, 0.0, {}, {}
        for family in text_string_to_metric_families(payload.decode()):
            for sample in family.samples:
                if not math.isfinite(sample.value):
                    continue
                if set(sample.labels) - {'service','operation','outcome','dependency','queue','le'}:
                    raise ValueError
                if sample.name == 'fincopilot_operations_total':
                    attempts += sample.value
                elif sample.name == 'fincopilot_operation_duration_seconds_sum':
                    duration += sample.value
                elif sample.name == 'fincopilot_operation_duration_seconds_count':
                    count += sample.value
                elif sample.name == 'fincopilot_dependency_state':
                    name = sample.labels.get('dependency')
                    if name not in {'database','cache','identity','broker','worker'}:
                        raise ValueError
                    health[name] = sample.value
                elif sample.name == 'fincopilot_queue_messages':
                    name = sample.labels.get('queue')
                    if name not in {'main','failed'}:
                        raise ValueError
                    queues[name] = sample.value
        return {'reachable': True, 'observed_attempts': attempts,
                'mean_duration_seconds': duration/count if count else None,
                'health': health, 'ready_messages': queues}
    except Exception:
        return {'reachable': False, 'observed_attempts': None, 'mean_duration_seconds': None,
                'health': None, 'ready_messages': None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--api', default='http://127.0.0.1:19001/metrics')
    parser.add_argument('--worker', default='http://127.0.0.1:19002/metrics')
    arguments = parser.parse_args()
    print(json.dumps({'api': read(arguments.api), 'worker': read(arguments.worker)}, indent=2))


if __name__ == '__main__':
    main()
