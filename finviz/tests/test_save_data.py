import sqlite3
from contextlib import closing

import pytest

from finviz.helper_functions.save_data import export_to_db


@pytest.mark.parametrize(
    ("headers", "columns"),
    [
        (["Ticker", "#", "%"], ["Ticker", "column_2", "column_3"]),
        (["P/E", "PE", "pe", "PE_2"], ["PE", "PE_2", "pe_3", "PE_2_2"]),
        (["No.", "Market Cap", "50D High", "52W Low"], ["No", "MarketCap", "High50D", "Low52W"]),
        (["Order", "1 Year"], ["Order", "1Year"]),
    ],
)
def test_export_to_db_column_names(tmp_path, headers, columns):
    path = tmp_path / "stocks.sqlite3"
    row = {header: f'value "{i}"' for i, header in enumerate(reversed(headers))}

    export_to_db(headers, [row], path)

    with closing(sqlite3.connect(path)) as db:
        result = db.execute("SELECT * FROM screener_results")
        assert [col[0] for col in result.description] == columns
        assert result.fetchall() == [tuple(row[header] for header in headers)]


def test_export_to_db_rejects_duplicate_source_headers(tmp_path):
    path = tmp_path / "stocks.sqlite3"
    headers = ["Price", "Price", "Ticker"]
    # The scraper's row dictionary can only retain one of the two prices.
    row = dict(zip(headers, ["10", "20", "ABC"], strict=True))

    with pytest.raises(ValueError, match="Duplicate screener headers"):
        export_to_db(headers, [row], path)
    assert not path.exists()
