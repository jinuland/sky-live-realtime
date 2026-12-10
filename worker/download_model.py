import json,pathlib,time
from huggingface_hub import snapshot_download
root=pathlib.Path('/opt/sky-gpu');model=pathlib.Path('/opt/sky-gpu/models/blackwell-qad');rev='f01e6a23ac6066aa9eb622cf94b6259442e70ec2'
# Download the complete maintained single-card stack; exclude the duplicate transformer/ directory.
snapshot_download('FastVideo/FastH3-OmniRef-NVFP4-QAD',revision=rev,local_dir=model,allow_patterns=['fastvideo_inference.json','modular_model_index.json','model_index.json','transformer_ref/**','text_encoder/**','processor/**','tokenizer/**','vae/**','audio_vae/**','scheduler/**','audio_scheduler/**','vae_decoder_nvfp4/**','vae_decoder_nvfp4_fast/**'],max_workers=8)
(root/'suite-results/model.json').write_text(json.dumps({'repo':'FastVideo/FastH3-OmniRef-NVFP4-QAD','revision':rev,'runtimeRevision':'4d0a10d98914b6f0110454a8dc4ef89662fc3ac0','precision':'Maintained NVFP4 QAD + native sparse FP4 attention, prefix FP8','finishedAt':time.time()},indent=2))
print('Model stack downloaded',flush=True)
