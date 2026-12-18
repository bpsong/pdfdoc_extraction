"""Read-only compatibility and conservative suggestions for the two admin pages."""

from test.visual.test_schema_editor_modules import _run_module

MODULE = "../admin-field-comparison.js"


def test_shapes_and_repeat_apply() -> None:
    result = _run_module(MODULE, """
        const fields = {
            a:{type:"Any",object_fields:{value:{type:"bool"}}},
            b:{type:"List[Any]",item_fields:{value:{type:"Optional[int]",alias:"Units",description:"PRIVATE"}}},
            tags:{type:"List[str]"}, money:{type:"float"}, opaque:{type:"Any"}
        };
        const steps = [{key:"extract",module:"standard_step.extraction.extract_pdf",
            class:"ExtractPdfTask",params:{fields}}];
        const form = {fields:{a:{type:"object", label:"Custom",properties:{}},
            money:{type:"integer",help:"Keep"}},business_validation:{rules:[{id:"unchanged"}]}};
        const rows = module.compareFields(steps, form);
        const next = module.addSelected(form,rows);
        const twice = module.addSelected(next,rows);
        return {next,original:form, same:JSON.stringify(next)===JSON.stringify(twice),
            states:Object.fromEntries(rows.map(row=>[row.path,row.status]))};
    """)
    assert result["same"] and "PRIVATE" not in str(result)
    assert result["states"]["b[].value"] == result["states"]["a.value"] == "missing"
    assert result["states"]["money"] == "incompatible"
    assert result["states"]["opaque"] == "unknown"
    fields = result["next"]["fields"]
    assert fields["b"]["items"]["properties"]["value"] == {
        "type": "integer", "required": False, "label": "Units",
    }
    assert fields["a"]["label"] == "Custom"
    assert fields["tags"]["items"] == {"type": "string"}
    assert result["next"]["business_validation"] == result["original"]["business_validation"]
    assert result["original"]["fields"]["a"]["properties"] == {}


def test_order_disabled_lookup_and_unknown_outputs() -> None:
    result = _run_module(MODULE, """
        const lookup = {key:"lookup", class:"CsvReferenceLookupTask",
            module:"standard_step.rules.csv_reference_lookup", params:{returns:[{field:"code"}]}};
        const form = {fields:{code:{type:"string",readonly:true}}};
        const steps = [{...lookup,enabled:false}, {key:"first",class:"ReviewGateTask"},
            lookup, {key:"second",class:"ReviewGateTask"}, {key:"custom",module:"custom_step.test"},lookup];
        return [1,3,6].map(i => module.compareFields(steps.slice(0,i),form)
            .map(row=>row.path+" "+row.status));
    """)
    assert "code form only" in result[0]
    assert result[1] == ["code supported"]
    assert "code unknown" in result[2] and "custom unknown" in result[2]
