# Private hosted app (PLAN item 9)

These files are copied into the private repo `huginn-muninn-private`:

| Here | In the private repo |
| --- | --- |
| `hosted/streamlit_app.py` | `streamlit_app.py` |
| `hosted/requirements.txt` | `requirements.txt` |
| `.streamlit/config.toml` | `.streamlit/config.toml` |
| (Kai's own) | `private/holdings.csv` (columns `name,kind,amount_nok,note`) |

The starter downloads this public repo, refreshes it hourly and runs `app/streamlit_app.py`
with `HM_HOSTED=1` and the private holdings file. Change holdings by editing
`private/holdings.csv` in the private repo; Streamlit restarts the app.

When one of these files changes, copy it into the private repo too (Streamlit reads the theme file when the app starts).
