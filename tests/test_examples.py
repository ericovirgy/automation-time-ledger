from scripts.validate_examples import main


def test_synthetic_examples_validate() -> None:
    assert main() == 0
