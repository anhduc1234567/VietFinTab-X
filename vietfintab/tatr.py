"""TATR structure model loader (CPU / CUDA / MPS)."""


def load_tatr(checkpoint, device):
    """Structure model only. The packaged TableExtractionPipeline also builds an
    EasyOCR reader (extra model download, unused here), so it is bypassed."""
    import torch
    from table_transformer.src import inference as inf
    from table_transformer.src.config import Config
    from table_transformer.detr.models import build_model

    pipe = inf.TableExtractionPipeline.__new__(inf.TableExtractionPipeline)
    pipe.det_model, pipe.det_device, pipe.str_device = None, device, device
    pipe.str_class_name2idx = inf.get_class_map("structure")
    pipe.str_class_idx2name = {v: k for k, v in pipe.str_class_name2idx.items()}
    pipe.str_class_thresholds = inf.get_structure_class_thresholds()
    args = type("Args", (object,), dict(Config.structure_config))
    args.device = device
    model, _, _ = build_model(args)
    model.load_state_dict(torch.load(str(checkpoint), map_location=torch.device(device)))
    model.to(device).eval()
    pipe.str_model = model
    return pipe
