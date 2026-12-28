"""MatSciBERT integration is intentionally deferred.

MatSciBERT is a pretrained scientific-language model, not a database and not
a guaranteed numerical property predictor. Add a task-specific extraction
pipeline only after creating and evaluating labelled examples.
"""

def extract_material_entities(text):
    raise NotImplementedError(
        "MatSciBERT extraction is a later stage. Do not use an unvalidated "
        "model to claim verified numerical properties."
    )
