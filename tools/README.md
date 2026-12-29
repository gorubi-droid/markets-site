# Site build tools

`site_build/build.py` builds the static site from the dashboard page (files/index.html of the Claude Data artifact), its datasets list (datasets.json: id -> dataset document), the CSV data folder and the two model pages:

    python3 tools/site_build/build.py <page.html> <datasets.json> <data_dir> <model_il.html> <model_global.html> <out_dir>

Then copy `<out_dir>/.` over the repo root and run `python3 brand/apply.py .` before committing.
