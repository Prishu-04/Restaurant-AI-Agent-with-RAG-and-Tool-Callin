"""Section and paragraph-aware chunk construction."""

from app.application.knowledge import DocumentBlock, KnowledgeChunk, ParsedDocument


class DocumentChunker:
    def __init__(self, chunk_size: int = 900, overlap: int = 120) -> None:
        if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
            raise ValueError("chunk size must be positive and overlap in [0, chunk_size)")
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, document: ParsedDocument) -> list[KnowledgeChunk]:
        groups: list[list[DocumentBlock]] = []
        current: list[DocumentBlock] = []
        current_length = 0
        current_section: str | None = None

        for block in document.blocks:
            text = block.text.strip()
            if not text:
                continue
            block = DocumentBlock(text, block.section, block.page_number, block.atomic)
            if current and block.section and current_section and block.section != current_section:
                groups.append(current)
                current = []
                current_length = 0
            separator = 2 if current else 0
            if (
                current
                and not block.atomic
                and current_length + separator + len(text) > self.chunk_size
            ):
                groups.append(current)
                overlap_blocks: list[DocumentBlock] = []
                overlap_length = 0
                for previous in reversed(current):
                    if previous.atomic or overlap_length + len(previous.text) > self.overlap:
                        break
                    overlap_blocks.insert(0, previous)
                    overlap_length += len(previous.text) + 2
                current = overlap_blocks
                current_length = sum(len(item.text) + 2 for item in current)
            if current and block.atomic and current_length:
                groups.append(current)
                current = []
                current_length = 0
            if block.atomic and len(block.text) > self.chunk_size:
                if current:
                    groups.append(current)
                    current = []
                    current_length = 0
                groups.append([block])
                current_section = block.section
                continue
            current.append(block)
            current_section = block.section or current_section
            current_length += (2 if len(current) > 1 else 0) + len(block.text)
            if block.atomic:
                groups.append(current)
                current = []
                current_length = 0

        if current:
            groups.append(current)

        chunks: list[KnowledgeChunk] = []
        last_signature: tuple[str, ...] | None = None
        for group in groups:
            text = "\n\n".join(block.text for block in group)
            signature = tuple(block.text for block in group)
            if signature == last_signature or not text:
                continue
            last_signature = signature
            pages = {block.page_number for block in group if block.page_number is not None}
            sections = [block.section for block in group if block.section]
            chunks.append(
                KnowledgeChunk(
                    chunk_index=len(chunks),
                    text=text,
                    section=sections[-1] if sections else None,
                    page_number=next(iter(pages)) if len(pages) == 1 else None,
                )
            )
        return chunks
