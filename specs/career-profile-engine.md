# Career Profile and Resume Engine Specification

## Purpose

The Career Profile and Resume Engine stores the user's verified career data as structured JSON and uses that data to create, manage, tailor, and export resume variants.

The structured career profile is the source of truth. Uploaded PDF and DOCX resumes are treated as source documents used for extraction and verification.

## Core Principles

- Store career information as structured data
- Preserve original uploaded files
- Never fabricate information
- Require user review before extracted data becomes verified
- Reuse verified data across job matching, applications, and resume generation
- Support multiple role-specific resume variants

## Core Entities

### Career Profile

Contains the user's complete verified career history.

Includes:

- Contact information
- Professional summary
- Skills
- Education
- Experience
- Projects
- Certifications
- Publications
- Languages
- Links

### Source Document

An uploaded PDF or DOCX used to extract career information.

Includes:

- Original filename
- Stored filename
- MIME type
- File size
- Extraction status
- Extracted text
- Upload timestamp

### Resume Variant

A role-specific resume created from the verified career profile.

Examples:

- Full Stack Developer
- Android Developer
- Cybersecurity Fresher

A resume variant selects and orders relevant profile data without inventing new facts.

## Workflow

1. User uploads a PDF or DOCX resume
2. Backend validates and stores the original file
3. Text is extracted
4. Extracted information is converted into structured JSON
5. Every extracted field is marked as unverified
6. User reviews and corrects the extracted data
7. Approved fields become verified career-profile data
8. User creates one or more resume variants
9. CareerOS uses the best variant for each job
10. User approves any tailoring before export or application

## Career Profile Schema

```json
{
  "id": "uuid",
  "version": 1,
  "contact": {
    "full_name": "",
    "email": "",
    "phone": "",
    "location": "",
    "links": []
  },
  "summary": "",
  "skills": [],
  "education": [],
  "experience": [],
  "projects": [],
  "certifications": [],
  "publications": [],
  "languages": [],
  "updated_at": "ISO-8601 timestamp"
}