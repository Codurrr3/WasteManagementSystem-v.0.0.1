# WasteFlow

A local, dependency-free first version of a smart waste collection dashboard. It uses Python's standard library and SQLite.

## Run

Requires Python 3.9 or newer.

```sh
python app.py
```

Open http://127.0.0.1:8000. Add bins and their fill levels, select bins in the desired order, assign a driver, and mark stops collected. Data persists in `waste.db`.

Run tests with `python -m unittest discover -s tests`.

## Scope

This first version is a local prototype for one trusted user. Fill levels are entered manually, and route order is chosen by the user. It does not yet include accounts, sensor integration, maps, live vehicle tracking, or automatic route optimization. Do not expose the server to the internet or use it for production data.
