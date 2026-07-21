# Data dictionary

## Extraction result

| Field | Meaning |
|---|---|
| `document_id` | Stable identifier derived from the source filename |
| `prompt_version` | Version used to produce a prediction; `gold` is reserved for expected records |
| `facts` | Atomic stated economic or operating values |
| `conflicts` | Competing values for the same economic measure |
| `summary` | Short source-grounded synthesis |
| `limitations` | Missing or ambiguous information relevant to the request |

## Economic fact

| Field | Rule |
|---|---|
| `metric` | Canonical lowercase snake_case name |
| `value` | Decimal number with sign preserved |
| `unit` | Stated scale, for example `eur_million`, `eur_million_per_year`, `percent`, or `gw` |
| `currency` | ISO-style three-letter currency for monetary values; otherwise `null` |
| `period` | Source period, approval date, basis, or named scenario |
| `status` | Economic status from the controlled list below |
| `evidence_line_ids` | One to five exact source lines supporting the fact |
| `note` | Optional short qualification or `null`; it must not introduce new facts |

## Status vocabulary

| Status | Use |
|---|---|
| `actual` | Reported historical outcome or balance |
| `approved` | Formally authorized amount |
| `committed` | Contracted or signed obligation |
| `forecast` | Projected future result |
| `assumption` | Input to a model or scenario |
| `estimate` | Indicative value without approval |
| `superseded` | Earlier value explicitly replaced |

The status list intentionally omits generic labels such as `current` or `planned`; those labels can
mask whether a number is authorized, contracted, projected, or merely assumed.
