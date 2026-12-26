"""Candidate-local BM25 + cosine retrieval with reciprocal rank fusion.

No global candidate index: evidence can never come from another application.
Full source blocks remain available to the matching agent to check omissions.
"""
import math
import re
from collections import Counter
from hireflow.core.azure import embed_texts
from hireflow.schemas.resumes import WorkflowError


def chunks_from_blocks(blocks: list[dict], size: int = 1200, overlap: int = 120) -> list[dict]:
    chunks = []
    # Prefer paragraph boundaries; split oversized paragraphs with bounded overlap.
    for block in blocks:
        for paragraph in re.split(r'\n\s*\n', block['text']):
            start = 0
            while start < len(paragraph):
                end = min(start + size, len(paragraph))
                if end < len(paragraph):
                    boundary = paragraph.rfind(' ', start + size // 2, end)
                    if boundary > start:
                        end = boundary
                text = paragraph[start:end].strip()
                if text:
                    chunks.append({'id': f'c{len(chunks)+1}', 'source_id': block['id'], 'text': text})
                if end == len(paragraph):
                    break
                start = max(start + 1, end - overlap)
    if len(chunks) > 180:
        raise WorkflowError('This resume produces too many evidence chunks. Use a shorter document.')
    return chunks


def tokens(text: str) -> list[str]:
    return re.findall(r'[\w+#.]+', text.casefold())


def bm25_scores(query: str, documents: list[str]) -> list[float]:
    counts = [Counter(tokens(text)) for text in documents]
    lengths = [sum(count.values()) for count in counts]
    average = sum(lengths) / max(len(lengths), 1) or 1
    scores = [0.0] * len(documents)
    for term in set(tokens(query)):
        frequency = sum(term in count for count in counts)
        idf = math.log(1 + (len(documents) - frequency + 0.5) / (frequency + 0.5))
        for i, count in enumerate(counts):
            tf = count[term]
            denominator = tf + 1.5 * (0.25 + 0.75 * lengths[i] / average)
            scores[i] += idf * tf * 2.5 / denominator
    return scores


def cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        raise WorkflowError('Embedding dimensions do not match.')
    denominator = math.sqrt(sum(x*x for x in a) * sum(y*y for y in b))
    return sum(x*y for x, y in zip(a, b)) / denominator if denominator else 0.0


def retrieve_evidence(blocks: list[dict], criteria: list[dict]):
    chunks = chunks_from_blocks(blocks)
    documents = [chunk['text'] for chunk in chunks]
    vectors, deployment = embed_texts(documents + [item['label'] for item in criteria])
    result = {}
    for query_index, criterion in enumerate(criteria):
        lexical = bm25_scores(criterion['label'], documents)
        semantic = [cosine(vector, vectors[len(chunks) + query_index]) for vector in vectors[:len(chunks)]]
        fused = [0.0] * len(chunks)
        for scores in (lexical, semantic):
            ranked = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)
            for rank, index in enumerate(ranked, 1):
                if scores[index] > 0:
                    fused[index] += 1.0 / (60 + rank)
        indexes = sorted(range(len(chunks)), key=lambda i: fused[i], reverse=True)[:4]
        result[criterion['id']] = [chunks[index] for index in indexes]
    return result, {'method': 'BM25 + cosine + RRF', 'embedding_deployment': deployment,
                    'chunk_count': len(chunks), 'chunk_characters': 1200, 'overlap_characters': 120,
                    'full_source_check': True}
