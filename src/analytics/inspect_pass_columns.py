
import pandas as pd
from pathlib import Path

MATCH_ID = 3895232

INPUT_PATH = Path(
    f"data/processed/passes_{MATCH_ID}.csv"
)


def main():

    df = pd.read_csv(INPUT_PATH)

    print("\nESTRUTURA DO CSV DE PASSES")
    print("=" * 60)

    print("\nCOLUNAS DISPONÍVEIS:")
    for column in df.columns:
        print(f"- {column}")

    print("\nTIPOS DE DADOS:")
    print(df.dtypes)

    print("\nEXEMPLO DE 5 PASSES:")
    print(df.head(5).to_string(index=False))

    print("\nCOORDENADAS DE DESTINO:")
    destination_columns = [
        column for column in df.columns
        if "end" in column.lower()
    ]

    print(destination_columns)


if __name__ == "__main__":
    main()
