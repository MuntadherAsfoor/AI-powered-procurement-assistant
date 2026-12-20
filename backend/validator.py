ALLOWED_STAGES = {
    "$match",
    "$group",
    "$project",
    "$addFields",
    "$set",
    "$sort",
    "$limit",
    "$skip",
    "$count",
    "$unwind",
    "$replaceRoot",
    "$replaceWith",
}

ALLOWED_OPERATORS = {
    # Comparison
    "$eq", "$ne", "$gt", "$gte", "$lt", "$lte",
    "$in", "$nin",

    # Logical
    "$and", "$or", "$not",

    # Aggregation
    "$sum", "$avg", "$min", "$max",
    "$first", "$last", "$push", "$addToSet",

    # Date
    "$year", "$month", "$dayOfMonth",
    "$dateToString", "$dateFromParts",

    # Conditional
    "$ifNull", "$cond", "$switch",

    # Conversion
    "$toDouble", "$toString", "$toInt",

    # Arrays
    "$arrayElemAt", "$filter", "$map",
    "$size", "$slice", "$concatArrays",

    # Arithmetic
    "$add", "$subtract", "$multiply",
    "$divide", "$mod", "$abs",
    "$round", "$ceil", "$floor",

    # String
    "$concat", "$toLower", "$toUpper",
    "$trim", "$substr",

    # Other
    "$literal", "$type",
}

ALLOWED_FIELDS = {
    "_id",
    "Creation Date",
    "Purchase Date",
    "Fiscal Year",
    "LPA Number",
    "Purchase Order Number",
    "Requisition Number",
    "Acquisition Type",
    "Sub-Acquisition Type",
    "Acquisition Method",
    "Sub-Acquisition Method",
    "Department Name",
    "Supplier Code",
    "Supplier Name",
    "Supplier Qualifications",
    "Supplier Zip Code",
    "CalCard",
    "Item Name",
    "Item Description",
    "Quantity",
    "Unit Price",
    "Total Price",
    "Classification Codes",
    "Normalized UNSPSC",
    "Commodity Title",
    "Class",
    "Class Title",
    "Family",
    "Family Title",
    "Segment",
    "Segment Title",
    "Location"
}

def check_operators(value):
    #Look through a dict/list (at any depth) and reject unknown $operators.
    if isinstance(value, dict):
        for key, nested in value.items():
            if key.startswith("$") and key not in ALLOWED_OPERATORS:
                raise ValueError(f"Operator not allowed: {key}")
            check_operators(nested)

    elif isinstance(value, list):
        for item in value:
            check_operators(item)


def validate_pipeline(pipeline):
    #Validate a MongoDB aggregation pipeline against allowed stages and operators.
    if not isinstance(pipeline, list):
        raise ValueError("Pipeline must be a list.")

    for stage in pipeline:
        if not isinstance(stage, dict) or len(stage) != 1:
            raise ValueError("Invalid aggregation stage.")

        stage_name, stage_body = next(iter(stage.items()))

        if stage_name not in ALLOWED_STAGES:
            raise ValueError(f"Stage not allowed: {stage_name}")

        check_operators(stage_body)

    return True
