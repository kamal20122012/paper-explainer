# Analysis: Attention Is All You Need (Vaswani et al., 2017, arXiv 1706.03762)

1. **Contribution (one sentence).** Drop recurrence entirely and build a translation model only from attention, letting every word look directly at every other word.
2. **Pain before.** RNNs read one token at a time through a fixed-size hidden state. (p.2: "This inherent sequential nature precludes parallelization within training examples, which becomes critical at longer sequence lengths.") Long-range information must pass through many steps. Attention existed but was "used in conjunction with a recurrent network" (p.2).
3. **Key insight.** Self-attention: each position computes a weighted mix of all positions, weights from query·key similarity. Constant path length between any two positions (Table 1, p.6), fully parallel.
4. **But → therefore.**
   - How does a word decide where to look? → queries, keys, values (p.3–4).
   - Large dot products push softmax into tiny-gradient regions → scale by 1/√d_k (p.4).
   - One attention pattern averages away distinct relations → multi-head, h = 8, d_k = d_v = 64, total cost similar to single head with full dimensionality (p.5).
   - Attention has no notion of order → sinusoidal positional encodings added to embeddings (p.6); learned embeddings gave nearly identical results (p.6, Table 3 row E).
   - Deep stacks → residual connection + layer norm around each sub-layer, N = 6 layers (p.3).
   - Decoder must not see the future → masked self-attention (p.3, p.5).
5. **Ablations (Table 3, EN→DE dev BLEU, p.9).** base (h=8) 25.8; (A) h=1 24.9; (E) learned positional embedding 25.7.
6. **Evidence.** WMT14 EN→DE 28.4 BLEU, improving over best previous results including ensembles by over 2 BLEU (p.1, p.8). WMT14 EN→FR 41.8 BLEU, single-model SOTA (p.1). Big model trained 3.5 days on 8 P100 GPUs (p.7, p.8); base model 12 hours (p.7). "a small fraction of the training costs of the best models from the literature" (p.1).
   - Table 2 (p.8), newstest2014, as displayed in s09. EN-DE BLEU: ByteNet 23.75; GNMT+RL 24.6; ConvS2S 25.16; MoE 26.03; GNMT+RL ensemble 26.30; ConvS2S ensemble 26.36; Transformer base 27.3; big 28.4. EN-FR BLEU: Deep-Att+PosUnk 39.2; GNMT+RL 39.92; ConvS2S 40.46; MoE 40.56; Deep-Att+PosUnk ensemble 40.4; GNMT+RL ensemble 41.16; ConvS2S ensemble 41.29; Transformer base 38.1; big 41.8.
   - Table 2 training cost (FLOPs, EN-DE column): GNMT+RL 2.3·10^19; ConvS2S 9.6·10^18; MoE 2.0·10^19; GNMT+RL ensemble 1.8·10^20; ConvS2S ensemble 7.7·10^19; Transformer base 3.3·10^18; big 2.3·10^19. Base vs ensembles: 7.7e19/3.3e18 ≈ 23×, 1.8e20/3.3e18 ≈ 55×. Note: big model's cost equals single GNMT+RL, so "cheap" claims are made about the base model.
7. **Legacy (context, not from the paper).** Basis of BERT (2018), GPT series and most modern LLMs.
   - (context) Hook beat 7 shows these Transformer-based models, captioned "some models built on it": GPT, BERT, T5, Claude, Gemini, Llama, Whisper, ViT.
8. **Running example.** "The animal didn't cross the street because it was too tired / wide." Coreference of "it" flips with the last word. (Example popularised by Google's 2017 blog post on the Transformer; used here as illustration, not a result from the paper.)
9. **Limits.** Self-attention cost grows as O(n²·d) with sequence length n (Table 1, p.6). Paper evaluates on translation and constituency parsing only.

## Simplifications we make (and say so)
- Attention weights for "it" in the hook are illustrative, not from a trained model.
- RNN "fading memory" is a picture of the vanishing-information intuition, not a measured quantity.
