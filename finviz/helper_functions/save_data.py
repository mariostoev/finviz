import csv
import io
import re
import sqlite3
from contextlib import closing


def create_connection(sqlite_file):
    """ Creates a database connection. """

    try:
        conn = sqlite3.connect(sqlite_file)
        return conn
    except sqlite3.Error as error:
        raise (
            "An error has occurred while connecting to the database: ",
            error.args[0],
        )


def __write_csv_to_stream(stream, headers, data):
    """Writes the data in CSV format to a stream."""

    dict_writer = csv.DictWriter(stream, headers)
    dict_writer.writeheader()
    dict_writer.writerows(data)


def export_to_csv(headers, data, filename=None, mode="w", newline=""):
    """Exports the generated table into a CSV file if a file is mentioned.
    Returns the CSV table as a string if no file is mentioned."""

    if filename:
        with open(filename, mode, newline=newline) as output_file:
            __write_csv_to_stream(output_file, headers, data)
        return None
    stream = io.StringIO()
    __write_csv_to_stream(stream, headers, data)
    return stream.getvalue()


def export_to_db(headers, data, filename):
    """ Exports the generated table into a SQLite database into a file."""

    headers = list(headers)
    if len(set(headers)) != len(headers):
        raise ValueError("Duplicate screener headers cannot be distinguished in row dictionaries")

    columns = []
    used = set()
    table_name = "screener_results"  # name of the table to be created

    for index, field in enumerate(headers, start=1):
        field_cleaned = re.sub(r"\W", "", field)
        field_cleaned = field_cleaned.replace("50DHigh", "High50D")
        field_cleaned = field_cleaned.replace("50DLow", "Low50D")
        field_cleaned = field_cleaned.replace("52WHigh", "High52W")
        field_cleaned = field_cleaned.replace("52WLow", "Low52W")

        # Punctuation can leave a blank name or make distinct headers collide.
        base = field_cleaned or f"column_{index}"
        name = base
        suffix = 2
        while name.lower() in used:
            name = f"{base}_{suffix}"
            suffix += 1
        used.add(name.lower())
        columns.append(f'"{name}" TEXT')

    # Keep values aligned with the original headers regardless of dictionary order.
    placeholders = ", ".join("?" for _ in headers)
    rows = (tuple(row.get(header) for header in headers) for row in data)
    with closing(create_connection(filename)) as conn:
        conn.execute(f"CREATE TABLE IF NOT EXISTS {table_name} ({', '.join(columns)});")
        try:
            with conn:
                conn.executemany(f"INSERT INTO {table_name} VALUES ({placeholders});", rows)
        except sqlite3.Error as error:
            print("An error has occurred", error.args[0])
