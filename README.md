# Election Scraper - 2017 edition

This tool is here for scraping the data about elections in 2017 in Czech republic.
The data are scraped per district, picked in https://www.volby.cz/pls/ps2017nss/ps3?xjazyk=CZ - you need to copy the link for the district.
That's done by clicking the `X` in `Výběr obce` column and copying the link for the website.
Everything else will be then done by the tool!

## Installation and preparation

Before you can use the tool, you need prepare your environment by running few easy steps:

Firstly, you need to create your virtual environment:
```shell
python3 -m venv venv
```

You need to "source it" in order to use it:
```shell
source venv/bin/activate # on Linux/MacOs
source venv\Scripts\activate # on Windows
```

After that, you need to install everything needed for running the application:
```shell
pip install -r requirements.txt
```

Now, we can run the application!

## Running the application

The application takes two arguments - URL and path to output file.
URL needs to start with `https://www.volby.cz/pls/ps2017nss/` (which is the base for the elections).
The output file needs to end with `.csv`, as we are creatign CSV file.
You cannot swap these arguments, the order is firstly URL and then output file.

The whole command looks like this:

```shell
python main.py "URL" "output-file.csv"
```
For example:
```shell
python main.py "https://www.volby.cz/pls/ps2017nss/ps32?xjazyk=CZ&xkraj=12&xnumnuts=7102" "vysledky-olomouc.csv"
```

Example result of such run is stored in `vysledky-olomouc.csv` file.