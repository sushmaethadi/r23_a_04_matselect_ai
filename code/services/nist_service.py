"""NIST adapter placeholder.

NIST Materials Data Repository access varies by dataset. There is no single
universal public endpoint that safely supports every dataset. Implement a
dataset-specific connector only after selecting a documented dataset/API.
"""

def search_nist(dataset_query):
    return {
        "query": dataset_query,
        "records": [],
        "status": "Not connected",
        "message": (
            "Select a specific NIST dataset and confirm its documented access "
            "method, license and provenance before enabling automated retrieval."
        )
    }
