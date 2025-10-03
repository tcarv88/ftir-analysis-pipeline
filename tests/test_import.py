def test_import():
    import ftir_pipeline
    assert hasattr(ftir_pipeline, "__all__")
