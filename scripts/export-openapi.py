#!/usr/bin/env python3
"""Export the actual API schema offline; --check detects backend schema drift."""
import argparse
import json
from pathlib import Path

from fincopilot_api.app import openapi_document

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    output = ROOT/'docs/api/openapi.json'
    content = json.dumps(openapi_document(), indent=2, sort_keys=True, ensure_ascii=False)+'\n'
    if args.check:
        if not output.exists() or output.read_text() != content:
            raise SystemExit('Backend OpenAPI drift; run make generate-api-client.')
        print('OpenAPI matches the actual backend schema.')
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(content)
        print('Exported local OpenAPI without service connections or secrets.')


if __name__ == '__main__':
    main()
