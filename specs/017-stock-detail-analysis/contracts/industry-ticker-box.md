# Industry Ticker-Box Contract

This contract covers the visible Discovery industry tape button only. It does not define a new
API, provider payload, or stored classification.

## Source

`industry_path_label` remains the full path and node id:

`Technology / Semiconductors / Semiconductor Equipment [semi]`

The Industry column, breadcrumbs, and button help use that string. The visible button text is
derived at render time and is not written back to the catalog or the tape frame.

## Visible label

| Input | Industry ticker box |
|---|---|
| `Technology / Semiconductors / Semiconductor Equipment [semi]` | `Semiconductor Equipment` |
| `Technology / Semiconductors [semiconductors]` | `Semiconductors` |
| `Semiconductors [semiconductors]` | `Semiconductors` |
| `[semi]` | `semi` |

Rules:

- Take the text after the final ` / `. If there is no ` / `, use the whole title.
- Omit one trailing bracketed node id in the form ` [node_id]`.
- Do not omit brackets that are part of the title and are not that trailing suffix.
- If the result is blank and the title is not, show the title with the node-id brackets removed.
- Do not show an ancestor section, the node id, or a blank label for a non-blank title.

## Unchanged surfaces

- Sector ticker boxes keep their current labels.
- Button help still includes the ticker, the full path, the node id, and the existing status and
  representation lines.
- Breadcrumbs still show the full path and node id.
- The stock-detail `Industry:` line and peer-comparison labels keep their current text.
- While stock detail is open, the industry caption stays hidden under FR-002a.

## Acceptance

A controlled industry tape passes only when every industry button shows the short label and the
same button's help, plus the breadcrumb, still exposes the full path and node id. A sector button
in the same journey keeps its existing label.
