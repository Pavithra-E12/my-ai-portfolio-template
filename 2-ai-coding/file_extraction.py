
"""Demonstration of extracting transaction data from a CSV file."""

import pandas as pd


def extract_transaction_data(file_path):
    """Read transaction records from a CSV file."""
    try:
        data = pd.read_csv(file_path)

        if data.empty:
            print("The CSV file contains no transaction records.")
            return None

        print("Transaction data extracted successfully!")
        print(f"Total records: {len(data)}")
        print("\nExtracted transaction data:")
        print(data.head())

        return data

    except FileNotFoundError:
        print("Error: CSV file not found.")
    except pd.errors.EmptyDataError:
        print("Error: The CSV file is empty.")
    except Exception as error:
        print(f"Error while extracting data: {error}")

    return None


if __name__ == "__main__":
    extract_transaction_data("card_transactions.csv")
