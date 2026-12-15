from tests.helpers.assertions import verify_disk_outputs
from application.ingestion_pipeline_runner import IngestionPipelineRunner
from application.assembler import PipelineAssembler


def test_ingestion_pipeline_run(tmp_path):
    input_dir = tmp_path / "input"
    output_dir = tmp_path / "output"

    input_dir.mkdir()
    output_dir.mkdir()

    # The loader requires at least one supported document.
    (input_dir / "sample.md").write_text(
        "# Test document\n\nThis is ingestion test content.",
        encoding="utf-8",
    )

    runner = IngestionPipelineRunner()

    runner.execute(
        in_dir=str(input_dir),
        out_dir=str(output_dir),
        chunk_size=100,
        chunk_overlap=10,
        use_sandbox=False,
    )

    verify_disk_outputs(str(output_dir))
