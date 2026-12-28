from services.openalex_service import search_openalex

if __name__ == "__main__":
    records = search_openalex("automotive high temperature materials", limit=5)
    print("Records returned:", len(records))
    for record in records:
        print(record.get("year"), record.get("title"), record.get("doi"))
