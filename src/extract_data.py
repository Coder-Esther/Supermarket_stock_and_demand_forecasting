"""Unzip the Kaggle download into data/raw.

Run from the project folder:  python -m src.extract_data
"""

from zipfile import ZipFile

from src import config

# Listed by name so that a missing file is caught here, not in a later stage.
EXPECTED_FILES = [
    "holidays_events.csv",
    "oil.csv",
    "stores.csv",
    "test.csv",
    "train.csv",
    "transactions.csv",
]


def extract_raw_data():
    """Extract the CSVs we need, skipping any that already exist."""
    if not config.RAW_ZIP.exists():
        raise FileNotFoundError(
            f"Download the Kaggle zip and save it as {config.RAW_ZIP}"
        )

    with ZipFile(config.RAW_ZIP) as archive:
        missing = set(EXPECTED_FILES) - set(archive.namelist())
        if missing:
            raise ValueError(f"The zip is missing: {sorted(missing)}")

        for name in EXPECTED_FILES:
            # Raw data is never overwritten, so it stays exactly as downloaded.
            if (config.RAW_DIR / name).exists():
                print(f"Already there: {name}")
            else:
                archive.extract(name, config.RAW_DIR)
                print(f"Extracted: {name}")


if __name__ == "__main__":
    extract_raw_data()
