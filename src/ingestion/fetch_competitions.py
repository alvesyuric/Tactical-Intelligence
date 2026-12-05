import json
from pathlib import Path

import requests


# Endereço da fonte de dados
URL = (
    "https://raw.githubusercontent.com/"
    "hudl/open-data/master/data/competitions.json"
)

# Caminho onde o arquivo será armazenado
OUTPUT_PATH = Path("data/raw/competitions.json")


def fetch_competitions():

    print("Conectando à StatsBomb...")

    response = requests.get(URL, timeout=30)

    # Verifica se a requisição foi bem-sucedida
    response.raise_for_status()

    # Converte o conteúdo JSON em estrutura Python
    competitions = response.json()

    # Cria a pasta de destino, caso não exista
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Salva os dados localmente
    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:

        json.dump(
            competitions,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("Download concluído!")
    print(f"Total de registros: {len(competitions)}")
    print(f"Arquivo salvo em: {OUTPUT_PATH}")


if __name__ == "__main__":
    fetch_competitions()        