# Contributing

1. Fork the repository and create a feature branch from `main`.
2. Keep all tests 100% offline using synthetic fixtures (never commit live scraped data).
3. Run `python3 -m compileall -q src tests` and `PYTHONPATH=src python3 -m unittest discover -s tests -v`.
4. Open a Pull Request with a clear description.
