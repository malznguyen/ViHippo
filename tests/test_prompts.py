import json

from vihippo import prompts_vi as prompts


def test_schema_prompt_keeps_v1_and_includes_examples():
    assert "sửa đổi" in prompts.RELATION_SCHEMA
    assert "có hiệu lực từ" in prompts.RELATION_SCHEMA
    triples = json.loads(prompts.TRIPLE_OUTPUT_V2)["triples"]
    assert {triple[1] for triple in triples} >= {"sửa đổi", "có hiệu lực từ"}
    assert "Cao đẳng XYZ" in prompts.TRIPLE_EXAMPLE_V2
    assert "${passage}" in prompts.TRIPLE_TEMPLATE[3]["content"]
    assert "${passage}" in prompts.TRIPLE_TEMPLATE_V2[3]["content"]
