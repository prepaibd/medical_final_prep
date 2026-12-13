from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator


class QuestionSource(BaseModel):
    pdf: str
    page: int
    # Printed page number in the book (None if unknown); `page` is the PDF page.
    book_page: Optional[int] = None
    fact_no: str
    raw_fact: str
    section: Optional[str] = None
    author: Optional[str] = None
    # A documented correction of the printed fact (shown below it); raw_fact itself stays as printed.
    correction: Optional[str] = None


class OptionsMap(BaseModel):
    a: str
    b: str
    c: str
    d: str

    def as_dict(self) -> dict[str, str]:
        return {"a": self.a, "b": self.b, "c": self.c, "d": self.d}


class Question(BaseModel):
    id: str
    type: Literal["single", "multiple_completion"]
    question: str
    statements: list[str] = Field(default_factory=list)
    question_footer: Optional[str] = None
    options: OptionsMap
    answer: Literal["a", "b", "c", "d"]
    explanation: str
    exam_tags: list[str] = Field(default_factory=list)
    source: QuestionSource

    @model_validator(mode="after")
    def validate_question_structure(self) -> "Question":
        opts = [v.strip() for v in self.options.as_dict().values()]
        if any(not o for o in opts):
            raise ValueError(f"Question {self.id} has an empty option.")
        if len(set(opts)) != 4:
            raise ValueError(f"Question {self.id} has duplicate options: {opts}")
        if self.type == "multiple_completion":
            if len(self.statements) < 2:
                raise ValueError(
                    f"Multiple-completion question {self.id} must have at least 2 statements."
                )
            if not self.question_footer:
                self.question_footer = "নিচের কোনটি সঠিক?"
        return self


class ChapterFile(BaseModel):
    chapter_id: str
    subject_id: str
    subject_name: str
    paper: str = ""
    chapter_no: int
    chapter_title: str
    reference_book: str = ""
    questions: list[Question]


class ChapterSummary(BaseModel):
    chapter_id: str
    file: str
    paper: str = ""
    chapter_no: int
    chapter_title: str
    reference_book: str = ""
    question_count: int
    single_count: int
    multiple_completion_count: int
    exam_tagged_count: int
    # Questions per exam category (BCS / MAT / DAT / অন্যান্য), for the exam filter.
    exam_type_counts: dict[str, int] = Field(default_factory=dict)
    author_counts: dict[str, int] = Field(default_factory=dict)


class SubjectCatalog(BaseModel):
    id: str
    name_bn: str
    name_en: str
    code: str
    accent: str
    chapters: list[ChapterSummary] = Field(default_factory=list)
    total_questions: int = 0


class Catalog(BaseModel):
    subjects: list[SubjectCatalog]
    total_questions: int
    total_chapters: int
