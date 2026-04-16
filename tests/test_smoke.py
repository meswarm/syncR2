from importlib import metadata


def test_package_metadata_exists():
    assert metadata.metadata("mesync")["Name"] == "mesync"
