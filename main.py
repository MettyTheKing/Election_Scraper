import argparse
from io import StringIO

import pandas
import requests
from bs4 import BeautifulSoup, ResultSet

BASE_URL = "https://www.volby.cz/pls/ps2017nss/"

def check_url(desired_url: str) -> str:
    """
    Check for URL if it starts with https://www.volby.cz/pls/ps2017nss/.
    If not, user is warned with exception and the program is stopped.
    :param desired_url: desired url from user's arguments
    :return: desired url
    """
    if desired_url.endswith(".csv"):
        raise argparse.ArgumentTypeError("You switched the desired URL with output file name, make sure it's correctly configured.")
    if not desired_url.startswith(BASE_URL):
        raise argparse.ArgumentTypeError("URL is not valid, it should start with " + BASE_URL)
    return desired_url

def check_output_file(output_file_path: str) -> str:
    """
    Check for correct file suffix
    :param output_file_path:
    :return:
    """
    if output_file_path.startswith(BASE_URL):
        raise argparse.ArgumentTypeError("You switched the output file name with desired URL, make sure it's correctly configured.")
    if not output_file_path.endswith(".csv"):
        raise argparse.ArgumentTypeError("Output file should end with .csv")
    return output_file_path

def clean_int(integer: str) -> int:
    """
    Clean integer from DataFrame from empty space or '\xa0'
    as in table can be numbers like '1 023' that can mess up the output in CSV.
    :param integer: integer that should be cleaned
    :return: cleaned integer
    """
    return int(integer.replace(" ", "").replace("\xa0", ""))

def initialize_parser_and_args() -> argparse.ArgumentParser:
    """
    Initialize argument parser and return arguments namespace.
    :return: arguments namespace
    """
    init_parser = argparse.ArgumentParser(description='')
    init_parser.add_argument('url', type=check_url, help='URL to scrape, should start with {}'.format(BASE_URL))
    init_parser.add_argument('output_file', type=check_output_file, help='Path to output file, should end with .csv')
    return init_parser

def shrink_columns_in_dataframe(dataframe: pandas.DataFrame) -> list:
    """
    Shrink DataFrame's columns from MultiIndex to single Index, remove duplicates.
    Used when there are multi-line headers.
    :param dataframe: DataFrame that should be updated
    :return: list of columns
    """
    return [col[1] if col[0] == col[1] else f"{col[0]} {col[1]}" for col in dataframe.columns]

def fetch_html(desired_url: str) -> str:
    """
    Fetch HTML page from URL.
    :param desired_url: desired URL
    :return: fetched HTML page
    """
    response = requests.get(desired_url)
    response.raise_for_status()
    return response.text

def get_district_tables(html: str) -> ResultSet:
    """
    Parse HTML page and return district tables.
    :param html: HTML page with district tables
    :return: district tables in HTML tags
    """
    # we parse the site using BeautifulSoup in order to get all HTML tags (for example containing link to municipality sites)
    site_soup = BeautifulSoup(html, "html.parser")
    # search site for all tables
    return site_soup.find_all('table')

def scrape_municipality(link: str, new_row: dict) -> dict:
    """
    Scrape municipality page from URL, convert it to DataFrame and parse
    data about election parties, votes, and more.
    :param link: link to municipality page
    :param new_row: row for municipality data
    :return: municipality data updated with election related data
    """
    # list the tables in municipality site
    municipality_tables = pandas.read_html("{}{}".format(BASE_URL, link), encoding="utf-8", header=None)
    # the first district_table is always summary saying number of registered, envelopes, how much from those were valid
    summary_table = municipality_tables.pop(0)
    # change the columns from multi index (as there are multi-lines) to single index and remove duplicates
    summary_table.columns = shrink_columns_in_dataframe(summary_table)

    new_row["registered"] = clean_int(str(summary_table['Voliči v seznamu'].values[0]))
    new_row["envelopes"] = clean_int(str(summary_table['Vydané obálky'].values[0]))
    new_row["valid"] = clean_int(str(summary_table['Platné hlasy'].values[0]))

    for municipality_table in municipality_tables:
        # configure columns that we want to use instead of the pre-made ones
        municipality_table.columns = [
            "party_num",
            "party_name",
            "valid_votes",
            "valid_votes_percents",
            "pref_votes"
        ]
        for muni_row in municipality_table.itertuples(index=True):
            party_name = muni_row.party_name
            # check again if the party is empty - if yes just skip adding the party and its votes
            if party_name != '-':
                if party_name not in output_dataframe.columns:
                    output_dataframe[party_name] = None
                new_row[party_name] = clean_int(str(muni_row.valid_votes))

    return new_row


def scrape_district(district_tables: ResultSet, output_dataframe: pandas.DataFrame) -> pandas.DataFrame:
    """
    Scrape district tables and data from parsed district tables.
    :param district_tables: Parsed district tables from the desired URL
    :param output_dataframe: Output DataFrame holding the whole CSV that will be written to desired output file.
    :return: updated output DataFrame
    """
    for district_table in district_tables:
        # create DataFrame for the district_table to easily access all needed data for municipality and get the one and only district_table
        # as we are going for each
        table_dataframe = pandas.read_html(StringIO(str(district_table)), header=None)[0]
        table_dataframe.columns = ["number", "municipality", "X"]

        # because we need to take link to the election site - stored in one of the <a> tags in <td> with `cislo` class
        # we have to load it differently as pandas' DataFrame is taking just data, not links and other things
        number_columns = district_table.find_all('td', class_='cislo')

        for table_row in table_dataframe.itertuples(index=True):
            number = str(table_row.number)

            # we need to skip records that doesn't contain any data, in DataFrame it contains '-' instead of being empty
            if number != '-':
                new_row = {"code": table_row.number, "location": table_row.municipality}
                # from the number_columns (containing all <td> also with <a> tags, pick the one for index in DataFrame)
                matched_column = number_columns[int(table_row.Index)]
                # get the link to municipality site
                link = matched_column.find('a')['href']
                # add new row to output DataFrame
                print("Scraping data for {}".format(table_row.municipality))
                output_dataframe.loc[len(output_dataframe)] = scrape_municipality(link, new_row)

    return output_dataframe

if __name__ == '__main__':
    parser = initialize_parser_and_args()
    args = parser.parse_args()

    url = str(args.url)
    output_file = args.output_file

    print(
f"""============================================
Welcome to Elections Scraper.
URL from where the votes will be scraped: {url}
And the CSV will be saved to: {output_file}
============================================""")

    desired_site = fetch_html(url)
    district_tables = get_district_tables(desired_site)

    output_dataframe = pandas.DataFrame(columns=[
        "code",
        "location",
        "registered",
        "envelopes",
        "valid"
    ])
    output_dataframe = scrape_district(district_tables, output_dataframe)

    # write to CSV
    output_dataframe.to_csv(output_file, index=False)
