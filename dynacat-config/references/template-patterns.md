# Custom API Template Patterns

Reusable Go template patterns for Dynacat custom-api widgets.

## Time Conversion: Minutes to HHhMMm

Convert integer minutes to `04h05m` format:

```
{{ printf "%02dh%02dm" (div (.Int "total_minutes") 60) (mod (.Int "total_minutes") 60) }}
```

Apply to each field individually. Works inside `{{ range }}` loops — use `.Int` (not `.JSON.Int`).

## Merging Multiple Data Sources

When an API returns arrays that need to be combined by date (e.g., steps from one endpoint, calories from another):

```go
{{ range .JSON.Array "merged_data" }}
  <tr>
    <td>{{ .String "date" }}</td>
    <td>{{ .Int "steps" }}</td>
    <td>{{ .Int "calories" }}</td>
  </tr>
{{ end }}
```

Prefer merging server-side in the backend API rather than in the template. Templates should iterate over a single pre-merged array.

## Defensive Field Access

When a field might not exist on every item in an array, use `Exists` or `IntOr`/`FloatOr`:

```
{{ if .JSON.Exists "heart_rate.avg" }}
  {{ .Float "heart_rate.avg" | toInt }} bpm
{{ else }}
  —
{{ end }}
```

Or with defaults:
```
{{ .IntOr "calories" 0 }}
```
