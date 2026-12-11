import fs from 'node:fs';
import { pipeline, env } from './source/packages/transformers/src/transformers.js';

env.allowRemoteModels = false;
const model = await pipeline('automatic-speech-recognition', './model', { dtype: 'q4', device: 'cpu' });
const pcm = fs.readFileSync(process.argv[2] + '.f32');
const audio = new Float32Array(pcm.buffer, pcm.byteOffset, pcm.byteLength / 4);
const result = await model(audio, { language: 'en', transcript_mode: 'verbatim', return_timestamps: 'word' });
fs.writeFileSync('words.json', JSON.stringify(result.chunks.map(({text, timestamp}) => [text, ...timestamp])));
await model.dispose();
