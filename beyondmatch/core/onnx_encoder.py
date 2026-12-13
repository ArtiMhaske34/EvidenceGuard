"""Run the official MiniLM ONNX transformer with sentence-model pooling on CPU."""
from pathlib import Path


class OnnxMiniLM:
    def __init__(self, directory):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        path = Path(directory)
        self.np = np
        self.tokenizer = Tokenizer.from_file(str(path/"tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        self.model = ort.InferenceSession(str(path/"onnx"/"model.onnx"), options,
                                          providers=["CPUExecutionProvider"])

    def encode(self, texts, normalize_embeddings=True, batch_size=32):
        scalar = isinstance(texts, str)
        if scalar:
            texts = [texts]
        batches = []
        np = self.np
        for start in range(0,len(texts),batch_size):
            tokens = self.tokenizer.encode_batch(texts[start:start+batch_size])
            features = {"input_ids": [row.ids for row in tokens],
                        "attention_mask": [row.attention_mask for row in tokens],
                        "token_type_ids": [row.type_ids for row in tokens]}
            inputs = {arg.name: np.asarray(features[arg.name], dtype=np.int64) for arg in self.model.get_inputs()}
            states = self.model.run(["last_hidden_state"], inputs)[0]
            mask = inputs["attention_mask"][..., None]
            vectors = (states*mask).sum(axis=1)/np.maximum(mask.sum(axis=1),1)
            if normalize_embeddings:
                vectors /= np.maximum(np.linalg.norm(vectors,axis=1,keepdims=True),1e-12)
            batches.append(vectors.astype(np.float32))
        embeddings = np.concatenate(batches) if batches else np.empty((0,384),dtype=np.float32)
        return embeddings[0] if scalar else embeddings
