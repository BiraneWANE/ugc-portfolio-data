import { describe, it, expect } from 'vitest';
import { loadVideos } from '../src/lib/videos.js';

const exemples = [{ title: 'Exemple' }];
const reponse = (status, body) => async () => ({ ok: status === 200, json: async () => body });

describe('loadVideos', () => {
  it('sans adresse du service : exemples', async () => {
    expect(await loadVideos(exemples, '')).toBe(exemples);
  });
  it('vidéos publiées : elles remplacent les exemples', async () => {
    const publiees = [{ title: 'Routine' }];
    expect(await loadVideos(exemples, 'https://api', reponse(200, publiees))).toEqual(publiees);
  });
  it('aucune vidéo publiée : exemples', async () => {
    expect(await loadVideos(exemples, 'https://api', reponse(200, []))).toBe(exemples);
  });
  it('service en panne : exemples', async () => {
    expect(await loadVideos(exemples, 'https://api', reponse(500, null))).toBe(exemples);
    expect(await loadVideos(exemples, 'https://api', async () => { throw new Error('réseau'); })).toBe(exemples);
  });
});
