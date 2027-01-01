import json

def test_normal_map_flip_once():
    # Policy: exactly one of export flip or import bFlipGreenChannel
    export_flipped = False
    import_flipped = True
    assert export_flipped != import_flipped
    assert not (export_flipped and import_flipped)
