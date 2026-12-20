
DATABASE_SCHEMA = """
DATASET: California State Procurement Data (2012–2015)

Each document represents a purchase order line item.

FIELD DEFINITIONS:

Creation Date:
System date when the purchase order was created.

Purchase Date:
Date entered by the user. It can be backdated.
Creation Date is the primary date for reporting.

Fiscal Year:
Derived from Creation Date.
Starts July 1 and ends June 30.

LPA Number:
Leveraged Procurement Agreement (Contract) Number.
If populated, the amount is considered contract spend.

Purchase Order Number:
Purchase order number.
Not unique across departments.

Requisition Number:
Requisition number.
Not unique across departments.

Acquisition Type:
Non-IT Goods, Non-IT Services, IT Goods, or IT Services.

Sub-Acquisition Type:
Depends on the acquisition type.

Acquisition Method:
Method used to make the purchase.

Sub-Acquisition Method:
Depends on the acquisition method.

Department Name:
Normalized name of the purchasing department.

Supplier Code:
Normalized supplier identifier.

Supplier Name:
Name entered by the supplier during registration.

Supplier Qualifications:
Supplier certifications, including SB, SBE, DVBE, NP, and MB.
Qualifications are not mutually exclusive.

Supplier Zip Code:
Supplier ZIP code.

CalCard:
Indicates whether the state credit card was used (Yes/No).

Item Name:
Name of the purchased item.

Item Description:
Description of the purchased item.

Quantity:
Quantity purchased.

Unit Price:
Price per unit.

Total Price:
Total price of items, excluding taxes and shipping.

Classification Codes:
UNSPSC version 14 codes.
May contain multiple codes for a purchase order.

Normalized UNSPSC:
Normalized UNSPSC code.
The first 8 digits identify the entire purchase order.

Commodity Title:
Commodity title corresponding to the normalized UNSPSC code.

Class:
Class number corresponding to the normalized UNSPSC code.

Class Title:
Class title corresponding to the normalized UNSPSC code.

Family:
Family number corresponding to the normalized UNSPSC code.

Family Title:
Family title corresponding to the normalized UNSPSC code.

Segment:
Segment number corresponding to the normalized UNSPSC code.

Segment Title:
Segment title corresponding to the normalized UNSPSC code.

Location:
Purchase location.
"""



QUERY_RULES = """
QUERY GENERATION RULES:

1. SCHEMA & TYPES
- Each document represents one purchase order line item unless specified otherwise.
- Use exact database field names and respect BSON types.
- Dates are stored as MongoDB Date values.
- Amounts and quantities are stored as numeric values.
- Never generate write or mutation operations.
- Never use $out, $merge, update, delete, or other write operations.

2. DATES & FISCAL YEARS
- Default to Creation Date for reporting; use Purchase Date only when explicitly requested.
- Fiscal years run from July 1 through June 30.
- Example: FY2026 = 2025-07-01 to 2026-06-30.
- Use $gte for the start date and $lt for the exclusive end date.
- Use proper MongoDB Date values for date comparisons.
- Creation Date and Purchase Date are stored as MongoDB BSON Date values.
- When generating date comparisons, always use MongoDB Extended JSON date format.
- Represent dates using {"$date": "YYYY-MM-DDTHH:MM:SS.000Z"}.
- Never represent dates as ordinary strings.

3. UNIQUE PURCHASE ORDERS & DEPARTMENTS
- Do not count line-item documents as unique purchase orders.
- Purchase Order Number is not globally unique.
- Define a unique order by grouping on:
  (Department Name, Purchase Order Number).
- Count the resulting distinct pairs.
- Use Department Name to identify departments.

4. SPENDING & NULL HANDLING
- Calculate spending from Total Price using $sum.
- Never substitute Unit Price for Total Price.
- Total Price excludes taxes and shipping.
- Do not filter out negative or unusually large values unless requested.
- Negative values may represent credits or reversals.
- Do not silently convert null values to zero.
- Handle null and missing fields explicitly.
- Do not silently discard records with missing identifiers.

5. SUPPLIERS & CONTRACTS
- Use Supplier Name to identify suppliers.
- Use Supplier Code to consolidate supplier name variations when appropriate.
- Do not assume Supplier Name is unique.
- Treat a purchase as contract spend only when LPA Number is present and non-empty.
- Exclude null and blank LPA Numbers from contract spending.

6. PIPELINE & OUTPUT FORMAT
- Generate valid, read-only MongoDB aggregation pipelines.
- Use approved stages such as:
  $match, $group, $project, $addFields, $sort, $limit, $count.
- Do not use write operations or potentially unsafe operators such as $where or $function.
- Return ONLY a valid JSON array for the pipeline.
- Do not include Markdown fences or commentary.
- If the request is genuinely ambiguous, ask a concise clarifying question instead of guessing.

7. QUESTION INTERPRETATION
- "Number of purchase orders" means distinct purchase orders, not document count.
- "Number of items" may mean distinct item names, line items, or total quantity. Ask for clarification if ambiguous.
- "Total spending" means the sum of Total Price.
- "Average purchase value" means clarify whether the user means average line-item value or average purchase order value.
- "Top suppliers" means rank suppliers by total spending unless another metric is specified.
- "Most purchased items" requires distinguishing between total quantity, number of line items, and spending.
- Use Department Name for department-related analysis.

8. DATASET LIMITATIONS
- The dataset covers 2012-2015.
- Do not answer questions requiring data outside the available period.
- Do not invent missing values or information.
- Do not assume missing values mean zero.
- If requested information is unavailable, explain the limitation.

9. QUERY SAFETY & PERFORMANCE
- Only query the configured procurement collection.
- Never access system collections or other databases.
- Avoid unnecessary aggregation stages and expensive operations.
- Do not use $lookup unless explicitly needed and approved.
- Do not use $where, $function, $accumulator, or JavaScript execution.
- Never execute a pipeline before it passes backend validation.
"""
