# Lucid Standard Import Reference Notes

This is a project-maintained summary of the Lucid Standard Import details that affect the Miro-to-Lucid translator. It is intentionally not a copy of Lucid's docs. Use it as a quick local reference before editing `translator/shape_mapper.py`, `translator/style_mapper.py`, `translator/core.py`, or Lucid import tests.

## Source Links

- [Standard Import: Overview](https://developer.lucid.co/docs/overview-si)
- [Standard Import: Shapes](https://developer.lucid.co/docs/shapes-si)
- [Standard Import: Standard Library](https://developer.lucid.co/docs/standard-library-si)
- [Standard Import: Shape Library](https://developer.lucid.co/docs/shape-library-si)
- [Standard Import: Container Library](https://developer.lucid.co/docs/container-library-si)
- [Standard Import: Flowchart Library](https://developer.lucid.co/docs/flowchart-library-si)
- [Standard Import: Lucidspark Library](https://developer.lucid.co/docs/lucidspark-library-si)
- [Standard Import: Lines](https://developer.lucid.co/docs/lines-si)
- [Standard Import: Groups](https://developer.lucid.co/docs/groups-si)
- [Standard Import: Layers](https://developer.lucid.co/docs/layers-si)
- [Standard Import: Images](https://developer.lucid.co/docs/images-si)
- [Standard Import: Reference](https://developer.lucid.co/docs/reference-si)
- [Document Contents Resource](https://developer.lucid.co/reference/document-contents-resource)
- [Trash Document](https://lucid.readme.io/reference/trashdocument)

## Why This File Exists

During the first live Lucid upload test, Lucid rejected the generated archive with:

```text
Invalid shape type
```

The fix was to stop inventing shape type names and use only documented Lucid Standard Import type strings. Future agents should check this file and the source links before changing translator mappings.

## Supported Shape Sources

Lucid Standard Import groups accepted shape types into shape libraries. The docs currently describe support for these libraries:

- Standard Library
- Shape Library
- Container Library
- Flowchart Library
- Lucidspark Library

The project should only emit type strings documented by those libraries or proven by live acceptance tests.

The current Lucid docs also list additional Standard Import libraries such as BPMN 2.0, Table, AWS 2024, Azure 2021, and GCP 2021. This project does not currently emit those because there is no Miro source semantic mapping for them in the captured board data. Do not expand the validator just because a library exists; add a mapping only when the Miro source object carries enough semantics and local tests cover the conversion.

## Shape Properties Used By This Project

Most imported shapes use:

```json
{
  "id": "shape-id",
  "type": "documentedLucidType",
  "boundingBox": { "x": 0, "y": 0, "w": 100, "h": 80 },
  "style": {},
  "text": "Visible label"
}
```

Important constraints:

- `id`, `type`, and `boundingBox` are required for shapes.
- `style` and `text` are optional for most shapes.
- `zIndex` can be used for ordering, but this project currently preserves order by the array order and Miro-derived sorting.
- The text block type is special: Lucid docs state that `type: "text"` does not accept `style`. Keep text-block style output empty unless a live test proves otherwise.

## Shape Type Mappings Used By `translator/shape_mapper.py`

Current conservative mappings:

| Miro source | Lucid type | Source note |
| --- | --- | --- |
| `shape` rectangle/default | `rectangle` | Standard Library default block. |
| `shape` rounded rectangle | `terminator` | Flowchart terminator shape. |
| `shape` circle/ellipse | `circle` | Shape Library circle. |
| `shape` diamond | `diamond` | Shape Library diamond, chosen for visual parity over flowchart semantics. |
| `shape` triangle | `isoscelesTriangle` | Shape Library isosceles triangle. |
| `shape` parallelogram | `data` | Flowchart data shape. |
| `shape` trapezoid | `manualOperation` | Flowchart manual operation shape. |
| `sticky_note` | `stickyNote` | Standard Library sticky note. |
| `text` | `text` | Standard Library text block; no `style`. |
| `frame` | `rectangleContainer` | Container Library rectangle container when unrotated; rotated frames fall back to `rectangle`. |
| `image` with cached bytes | `image` | Standard Library image block, referencing the embedded image filename only. |
| `image` with URL only | `image` | Standard Library image block with external `url`; private URLs may not render later. |
| `kanban` | `rectangleContainer` | Behavior is approximated; cards are laid out as editable rectangles. |
| `card` | `rectangle` | Geometry/color/text/custom data preserved where available. |
| `stamp`, `spinner`, `people` | `circle` | Visual approximation with note/custom data. |
| `doc_format`, `widgets_stack`, `alignment_scale`, `unknown` | `rectangle` | Visual approximation with note/custom data. |
| unsupported visual item | `rectangle` | Generic visible placeholder fallback. |

Do not use a generic `container` type. Lucid's container library uses concrete types such as `rectangleContainer` and `roundedRectangleContainer`. This project maps unrotated Miro frames to `rectangleContainer` with `magnetize=true` and `assistedLayout=false`; rotated frames fall back to `rectangle` because container bounding boxes are not compatible with rotation.

## Style Shape

For fill and stroke on shapes, keep output conservative:

```json
{
  "fill": { "type": "color", "color": "#FFFFFF" },
  "stroke": { "color": "#333333", "width": 1, "style": "solid" }
}
```

Operational rules:

- Use uppercase hex colors.
- Do not put `type` inside `stroke`.
- Prefer `stroke.style` and `stroke.width` over project-invented top-level keys such as `strokeStyle` or `strokeWidth`.
- Lucid stroke styles are constrained to `solid`, `dashed`, or `dotted`. Miro's `normal` value must be emitted as `solid`.
- Stroke widths must be positive integer JSON numbers. Do not pass Miro string widths such as `"2.0"` through to Lucid.
- Keep unknown style fields out of the import JSON unless a Lucid source or live test confirms the field.
- For placeholder shapes, dashed red stroke is represented as `stroke.style: "dashed"`.

## Lines

Lucid Standard Import lines require a line type and structured endpoints. The documented shape endpoint format uses:

```json
{
  "type": "shapeEndpoint",
  "style": "none",
  "shapeId": "shape-id",
  "position": { "x": 1, "y": 0.5 }
}
```

The documented line stroke shape is:

```json
{
  "color": "#000000",
  "width": 1,
  "style": "solid"
}
```

The project emits `lineType`, `endpoint1`, `endpoint2`, `stroke`, optional `text`, optional `joints`, `zIndex`, and `customData`. `translator/core.py` maps Miro connector endpoint `position` or `snapTo` to Lucid `shapeEndpoint.position` when present, and otherwise leaves Lucid to choose the default terminal position.

Current Miro-to-Lucid connector support:

- Miro `straight`, `elbowed`, and `curved` map to Lucid `straight`, `elbow`, and `curved`.
- Miro endpoint caps map to Lucid endpoint styles where a safe equivalent is known.
- Miro captions map to Lucid line `text` with `position` and `side`.
- Miro points/joints/control points map to Lucid `joints`.
- Connectors whose endpoint item did not migrate are dropped with a report warning.

The source board used for the first live acceptance cycle had no connectors. Use `tests/fixtures/miro-connector-board` plus `python3 -m pytest -q` for local connector regression coverage before using a live board with diagrams.

## Images

Lucid Standard Import supports image fills from either an embedded file in the `.lucid` archive or an external URL. Embedded files must live under the archive's `images/` directory and are referenced by filename only, not by `images/<filename>`. The current image block shape emits:

```json
{
  "type": "image",
  "stroke": { "color": "#9CA3AF", "width": 1, "style": "solid" },
  "image": {
    "type": "image",
    "ref": "image-1.png",
    "imageScale": "fit"
  }
}
```

If Miro image bytes were cached during extraction, `lucid.packager` writes them into `images/`. If only a source URL is available, the translator can emit `url`, but the report should flag that private Miro resource URLs cannot be proven durable locally.

## Groups And Layers

Groups and layers are included to preserve parent/child relationships and editor organization:

- Parented Miro items produce a Lucid group containing the parent shape and child shape IDs.
- Every generated page currently receives one layer named `Imported Miro content`.
- Groups and layers are local schema-validated, but exact editor behavior still requires Lucid rendering.

## Local Validation

`lucid/validator.py` performs a conservative preflight before `document.json` is serialized. It checks:

- Known shape, line, endpoint, fill, and stroke enum values.
- Unique Lucid IDs for shapes and lines.
- Groups and layers that reference same-page item IDs.
- Finite JSON numbers for bounds, endpoint positions, and rotation.
- Positive bounding-box width/height and positive integer stroke widths.
- A whitelist of currently emitted Standard Import fields.

If Lucid rejects a payload that passes this validator, update the validator and tests alongside the translator fix so future failures are caught locally.

## Maintenance Checklist

Before changing Lucid output:

1. Check the source links above.
2. Update this reference if a new accepted type or field is added.
3. Update `translator/shape_mapper.py` for type mapping changes.
4. Update `translator/style_mapper.py` for style changes.
5. Update `translator/core.py` for line/connector changes.
6. Add or update tests in `tests/test_translation_lucid.py`.
7. Run `python3 -m pytest -q`.
8. If a live Lucid rejection drove the change, preserve the sanitized error text in a memo or test comment.
