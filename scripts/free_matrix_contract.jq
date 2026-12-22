# Shape/type gate for the published free-matrix.json artifact.
#
# Shared by CI (run-optimizer.yml) and pytest so both execute identical bytes:
# the artifact is a bare array of four rows, each carrying all seven keys with
# the documented types. A sentinel string in a ZDR field, a dropped key or a
# wrong row count is a contract violation, not data.
type == "array"
and length == 4
and all(.[];
  has("label") and has("flags") and has("model_id")
  and has("zdr_eligible") and has("trains_on_data")
  and has("retention_days") and has("limited_regions")
  and (.model_id | . == null or (type == "string" and . != "Error" and . != "None"))
  and (.label | type == "string")
  and (.flags | type == "string")
  and (.zdr_eligible | . == null or type == "boolean")
  and (.trains_on_data | . == null or type == "boolean")
  and (.retention_days | . == null or (type == "number" and . == floor))
  and (.limited_regions | . == null or type == "boolean")
)
