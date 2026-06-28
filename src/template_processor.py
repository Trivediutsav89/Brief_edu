"""
Template processor for EduBrief - handles template rendering and data extraction.
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from jinja2 import Environment, FileSystemLoader, Template, TemplateNotFound
from jinja2.exceptions import TemplateError as Jinja2TemplateError

from exceptions import TemplateError, TemplateNotFoundError


class TemplateProcessor:
    """Handles template loading, data extraction, and rendering for EduBrief"""

    def __init__(self, templates_dir: Path):
        """Initialize the template processor with templates directory"""
        self.templates_dir = Path(templates_dir)
        self.templates_dir.mkdir(parents=True, exist_ok=True)

        # Setup Jinja2 environment
        self.env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=False,  # We're dealing with markdown, not HTML
            trim_blocks=True,
            lstrip_blocks=True,
        )

        # Add custom filters
        self.env.filters.update(
            {
                "format_date": self._format_date,
                "format_hours": self._format_hours,
                "to_json": json.dumps,
                "from_json": json.loads,
                "markdown_list": self._markdown_list,
                "indent": self._indent_text,
            }
        )

    def _format_date(
        self, date_obj: Union[datetime, str], format_str: str = "%B %d, %Y"
    ) -> str:
        """Format date for template rendering"""
        if isinstance(date_obj, str):
            return date_obj
        if isinstance(date_obj, datetime):
            return date_obj.strftime(format_str)
        return str(date_obj)

    def _format_hours(self, hours: Union[int, float, str]) -> str:
        """Format hours for display"""
        try:
            hours_num = float(hours)
            if hours_num == int(hours_num):
                return f"{int(hours_num)} hours"
            return f"{hours_num:.1f} hours"
        except (ValueError, TypeError):
            return str(hours)

    def _markdown_list(self, items: List[str], ordered: bool = False) -> str:
        """Convert list to markdown format"""
        if not items:
            return ""

        if ordered:
            return "\n".join(f"{i + 1}. {item}" for i, item in enumerate(items))
        else:
            return "\n".join(f"- {item}" for item in items)

    def _indent_text(self, text: str, spaces: int = 2) -> str:
        """Indent text by specified number of spaces"""
        indent = " " * spaces
        return "\n".join(
            f"{indent}{line}" if line.strip() else line for line in text.split("\n")
        )

    def extract_structured_data(
        self, content: str, content_type: str
    ) -> Dict[str, Any]:
        """Extract structured data from AI-generated content"""
        extractors = {
            "course_timeline": self._extract_timeline_data,
            "mcq_questions": self._extract_mcq_data,
            "project_ideas": self._extract_project_data,
            "lab_practicals": self._extract_lab_data,
        }

        extractor = extractors.get(content_type, self._extract_generic_data)
        return extractor(content)

    def _extract_timeline_data(self, content: str) -> Dict[str, Any]:
        """Extract course timeline data from AI response"""
        data = {
            "course_name": "",
            "course_code": "",
            "total_weeks": 0,
            "total_hours": 0,
            "theory_hours": 0,
            "practical_hours": 0,
            "average_hours_per_week": 0,
            "course_format": "",
            "course_level": "",
            "weekly_content": "",
            "assessment_calendar": "",
            "milestones": "",
            "prerequisites": "",
            "technology_requirements": "",
            "study_recommendations": "",
            "self_assessment": "",
            "instructor_support": "",
            "technical_resources": "",
            "generation_date": datetime.now().strftime("%B %d, %Y"),
            "model_info": "",
        }

        # Extract course information using regex patterns
        patterns = {
            "course_name": r"(?:Course Name|Title):\s*([^\n]+)",
            "course_code": r"(?:Course Code|Code):\s*([^\n]+)",
            "total_weeks": r"(?:Duration|Total Duration):\s*(\d+)\s*weeks?",
            "total_hours": r"(?:Total Hours?|Duration):\s*(\d+)\s*hours?",
            "course_format": r"(?:Format|Course Format):\s*([^\n]+)",
            "course_level": r"(?:Level|Course Level):\s*([^\n]+)",
        }

        for key, pattern in patterns.items():
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                value = match.group(1).strip()
                if key in ["total_weeks", "total_hours"]:
                    try:
                        data[key] = int(value)
                    except ValueError:
                        data[key] = 0
                else:
                    data[key] = value

        # Calculate derived values
        if data["total_hours"] and data["total_weeks"]:
            data["average_hours_per_week"] = round(
                data["total_hours"] / data["total_weeks"], 1
            )

        # Extract sections
        sections = {
            "weekly_content": r"(?:Weekly Schedule|Week\s*\d+|Weekly Breakdown)(.*?)(?=Assessment Calendar|Milestone|Prerequisites|$)",
            "assessment_calendar": r"(?:Assessment Calendar|Assessment Schedule)(.*?)(?=Milestone|Prerequisites|Study Recommendations|$)",
            "milestones": r"(?:Milestone Checkpoints?|Learning Milestones?)(.*?)(?=Prerequisites|Study Recommendations|Support Resources|$)",
            "prerequisites": r"(?:Prerequisites?|Before Starting)(.*?)(?=Technology Requirements|Study Recommendations|Support Resources|$)",
            "technology_requirements": r"(?:Technology Requirements?|Software Requirements?)(.*?)(?=Study Recommendations|Support Resources|$)",
            "study_recommendations": r"(?:Study Recommendations?|Study Schedule)(.*?)(?=Self-Assessment|Support Resources|$)",
        }

        for key, pattern in sections.items():
            match = re.search(pattern, content, re.IGNORECASE | re.DOTALL)
            if match:
                data[key] = match.group(1).strip()

        return data

    def _extract_mcq_data(self, content: str) -> Dict[str, Any]:
        """Extract MCQ data from AI response"""
        data = {
            "questions": [],
            "total_questions": 0,
            "difficulty_distribution": {"Easy": 0, "Medium": 0, "Hard": 0},
            "topics_covered": [],
            "generation_date": datetime.now().strftime("%B %d, %Y"),
            "model_info": "",
        }

        # Extract individual questions
        question_pattern = r"\*\*Question\s+(\d+):\*\*\s*(.*?)\s*\((Easy|Medium|Hard)\)\s*\n(.*?)\n\*\*Correct Answer:\*\*\s*([A-D])\s*\n\*\*Topic:\*\*\s*(.*?)\s*\n\*\*Explanation:\*\*\s*(.*?)(?=\*\*Question|\Z)"

        questions = re.findall(question_pattern, content, re.DOTALL | re.IGNORECASE)

        for match in questions:
            (
                question_num,
                question_text,
                difficulty,
                options_text,
                correct_answer,
                topic,
                explanation,
            ) = match

            # Parse options
            options = {}
            option_lines = options_text.strip().split("\n")
            for line in option_lines:
                option_match = re.match(r"([A-D])\)\s*(.*)", line.strip())
                if option_match:
                    options[option_match.group(1)] = option_match.group(2).strip()

            question_data = {
                "number": int(question_num),
                "question": question_text.strip(),
                "difficulty": difficulty,
                "options": options,
                "correct_answer": correct_answer,
                "topic": topic.strip(),
                "explanation": explanation.strip(),
            }

            data["questions"].append(question_data)
            data["difficulty_distribution"][difficulty] += 1

            if topic.strip() not in data["topics_covered"]:
                data["topics_covered"].append(topic.strip())

        data["total_questions"] = len(data["questions"])
        return data

    def _extract_project_data(self, content: str) -> Dict[str, Any]:
        """Extract project ideas data from AI response"""
        data = {
            "projects": [],
            "total_projects": 0,
            "difficulty_levels": set(),
            "technologies": set(),
            "generation_date": datetime.now().strftime("%B %d, %Y"),
            "model_info": "",
        }

        # Extract project sections
        project_pattern = r"(?:^|\n)(?:\*\*)?(?:Project\s+\d+|#\s*Project)(?:\*\*)?\s*:?\s*(.*?)(?=(?:^|\n)(?:\*\*)?(?:Project\s+\d+|#\s*Project)|\Z)"

        projects = re.findall(
            project_pattern, content, re.DOTALL | re.MULTILINE | re.IGNORECASE
        )

        for i, project_content in enumerate(projects, 1):
            # Extract project details
            title_match = re.search(
                r"(?:Title|Name):\s*([^\n]+)", project_content, re.IGNORECASE
            )
            description_match = re.search(
                r"(?:Description|Overview):\s*(.*?)(?=(?:Difficulty|Technologies|Requirements|Timeline|Objectives):|$)",
                project_content,
                re.IGNORECASE | re.DOTALL,
            )
            difficulty_match = re.search(
                r"(?:Difficulty|Level):\s*([^\n]+)", project_content, re.IGNORECASE
            )

            project_data = {
                "number": i,
                "title": title_match.group(1).strip()
                if title_match
                else f"Project {i}",
                "description": description_match.group(1).strip()
                if description_match
                else "",
                "difficulty": difficulty_match.group(1).strip()
                if difficulty_match
                else "Medium",
                "content": project_content.strip(),
            }

            data["projects"].append(project_data)
            if project_data["difficulty"]:
                data["difficulty_levels"].add(project_data["difficulty"])

        data["total_projects"] = len(data["projects"])
        data["difficulty_levels"] = list(data["difficulty_levels"])
        data["technologies"] = list(data["technologies"])

        return data

    def _extract_lab_description(self, content: str) -> str:
        """Extract lab description from content"""
        # Look for description in procedure section or first paragraph
        proc_section = re.search(
            r"## Procedure\s*(.*?)(?=###|##|$)",
            content,
            re.DOTALL | re.IGNORECASE,
        )
        if proc_section:
            first_para = proc_section.group(1).strip().split("\n")[0]
            if (
                first_para
                and not first_para.startswith("#")
                and not first_para.startswith("-")
            ):
                return first_para

        # Fallback to first substantial paragraph
        lines = content.strip().split("\n")
        for line in lines:
            line = line.strip()
            if (
                line
                and not line.startswith("#")
                and not line.startswith("*")
                and not line.startswith("-")
                and len(line) > 20
            ):
                return line

        return "Practical laboratory session focusing on course concepts."

    def _extract_lab_data(self, content: str) -> Dict[str, Any]:
        """Extract lab practicals data from AI response"""
        data = {
            "labs": [],
            "total_labs": 0,
            "estimated_duration": "0 hours",
            "generation_date": datetime.now().strftime("%B %d, %Y"),
            "model_info": "",
        }

        # Extract lab sections using the new format: **Lab [Number]: [Title]**
        lab_pattern = r"\*\*Lab\s+(\d+):\s*(.*?)\*\*(.*?)(?=\*\*Lab\s+\d+:|\Z)"

        labs = re.findall(
            lab_pattern, content, re.DOTALL | re.MULTILINE | re.IGNORECASE
        )

        total_duration = 0
        for lab_match in labs:
            lab_number, lab_title, lab_content = lab_match

            # Extract lab details from content
            duration_match = re.search(
                r"\*\*Duration:\*\*\s*(\d+(?:\.\d+)?)\s*hours?",
                lab_content,
                re.IGNORECASE,
            )

            difficulty_match = re.search(
                r"\*\*Difficulty:\*\*\s*([^\n]+)",
                lab_content,
                re.IGNORECASE,
            )

            prerequisites_match = re.search(
                r"\*\*Prerequisites:\*\*\s*([^\n]+)",
                lab_content,
                re.IGNORECASE,
            )

            # Extract objectives
            objectives = []
            objectives_section = re.search(
                r"## Objectives\s*(.*?)(?=##|$)",
                lab_content,
                re.DOTALL | re.IGNORECASE,
            )
            if objectives_section:
                obj_lines = re.findall(r"- (.+)", objectives_section.group(1))
                objectives = [obj.strip() for obj in obj_lines]

            # Extract materials/software
            materials = []
            setup_section = re.search(
                r"## Setup Requirements\s*(.*?)(?=##|$)",
                lab_content,
                re.DOTALL | re.IGNORECASE,
            )
            if setup_section:
                mat_lines = re.findall(
                    r"\*\*(?:Software|Resources):\*\*\s*(.+)", setup_section.group(1)
                )
                for line in mat_lines:
                    materials.extend([item.strip() for item in line.split(",")])

            # Extract deliverables
            deliverables = []
            assessment_section = re.search(
                r"## Assessment\s*(.*?)(?=##|$)",
                lab_content,
                re.DOTALL | re.IGNORECASE,
            )
            if assessment_section:
                deliv_section = re.search(
                    r"\*\*Deliverables:\*\*\s*(.*?)(?=\*\*|$)",
                    assessment_section.group(1),
                    re.DOTALL,
                )
                if deliv_section:
                    deliv_lines = re.findall(r"- (.+)", deliv_section.group(1))
                    deliverables = [deliv.strip() for deliv in deliv_lines]

            duration = 0
            if duration_match:
                try:
                    duration = float(duration_match.group(1))
                    total_duration += duration
                except ValueError:
                    pass

            lab_data = {
                "number": int(lab_number),
                "title": lab_title.strip(),
                "duration": f"{duration} hours" if duration else "2 hours",
                "difficulty": difficulty_match.group(1).strip()
                if difficulty_match
                else "Intermediate",
                "prerequisites": prerequisites_match.group(1).strip()
                if prerequisites_match
                else "Previous lab completion",
                "objectives": objectives
                if objectives
                else ["Apply course concepts through hands-on practice"],
                "materials": materials
                if materials
                else ["Computer with required software", "Lab instructions"],
                "deliverables": deliverables
                if deliverables
                else ["Completed lab exercises", "Lab report"],
                "content": lab_content.strip(),
                "description": self._extract_lab_description(lab_content),
            }

            data["labs"].append(lab_data)

        data["total_labs"] = len(data["labs"])
        data["estimated_duration"] = (
            f"{total_duration} hours"
            if total_duration
            else f"{len(data['labs']) * 2} hours"
        )

        return data

    def _extract_generic_data(self, content: str) -> Dict[str, Any]:
        """Extract generic data for unknown content types"""
        return {
            "content": content,
            "generation_date": datetime.now().strftime("%B %d, %Y"),
            "model_info": "",
        }

    def render_template(
        self, content_type: str, data: Dict[str, Any], model_info: str = ""
    ) -> str:
        """Render content using the appropriate template"""
        # Add model info to data
        data["model_info"] = model_info

        template_file = f"{content_type}.md"

        try:
            template = self.env.get_template(template_file)
            rendered_content = template.render(**data)
            return rendered_content.strip()

        except TemplateNotFound:
            # Fallback to simple formatting if template doesn't exist
            return self._render_fallback(content_type, data)

        except Jinja2TemplateError as e:
            raise TemplateError(f"Template rendering failed: {e}", content_type)

    def _render_fallback(self, content_type: str, data: Dict[str, Any]) -> str:
        """Fallback rendering when template is not found"""
        fallback_templates = {
            "course_timeline": self._render_timeline_fallback,
            "mcq_questions": self._render_mcq_fallback,
            "project_ideas": self._render_project_fallback,
            "lab_practicals": self._render_lab_fallback,
        }

        renderer = fallback_templates.get(content_type, self._render_generic_fallback)
        return renderer(data)

    def _render_timeline_fallback(self, data: Dict[str, Any]) -> str:
        """Fallback rendering for course timeline"""
        return f"""# {data.get("course_name", "Course")} - Course Timeline

**Course Code:** {data.get("course_code", "N/A")}
**Duration:** {data.get("total_weeks", 0)} weeks ({data.get("total_hours", 0)} hours total)

## Course Overview

{data.get("weekly_content", "No content available")}

## Assessment Calendar

{data.get("assessment_calendar", "No assessment information available")}

---

*Generated by EduBrief on {data.get("generation_date", "N/A")}*
*Model: {data.get("model_info", "N/A")}*
"""

    def _render_mcq_fallback(self, data: Dict[str, Any]) -> str:
        """Fallback rendering for MCQ questions"""
        content = f"""# Multiple Choice Questions

**Total Questions:** {data.get("total_questions", 0)}
**Topics Covered:** {", ".join(data.get("topics_covered", []))}

---

"""

        for question in data.get("questions", []):
            content += f"""**Question {question.get("number", "?")}:** {question.get("question", "")} ({question.get("difficulty", "Medium")})

"""
            for letter, option in question.get("options", {}).items():
                content += f"{letter}) {option}\n"

            content += f"""
**Correct Answer:** {question.get("correct_answer", "?")}
**Topic:** {question.get("topic", "N/A")}
**Explanation:** {question.get("explanation", "No explanation provided")}

---

"""

        content += f"""
*Generated by EduBrief on {data.get("generation_date", "N/A")}*
*Model: {data.get("model_info", "N/A")}*
"""
        return content

    def _render_project_fallback(self, data: Dict[str, Any]) -> str:
        """Fallback rendering for project ideas"""
        content = f"""# Project Ideas

**Total Projects:** {data.get("total_projects", 0)}

---

"""

        for project in data.get("projects", []):
            content += f"""## Project {project.get("number", "?")}: {project.get("title", "Untitled")}

**Difficulty:** {project.get("difficulty", "Medium")}

{project.get("content", "No description available")}

---

"""

        content += f"""
*Generated by EduBrief on {data.get("generation_date", "N/A")}*
*Model: {data.get("model_info", "N/A")}*
"""
        return content

    def _render_lab_fallback(self, data: Dict[str, Any]) -> str:
        """Fallback rendering for lab practicals"""
        content = f"""# Laboratory Practicals

**Total Labs:** {data.get("total_labs", 0)}
**Estimated Duration:** {data.get("estimated_duration", "N/A")}

---

"""

        for lab in data.get("labs", []):
            content += f"""## Lab {lab.get("number", "?")}: {lab.get("title", "Untitled")}

**Duration:** {lab.get("duration", "2 hours")}

{lab.get("content", "No description available")}

---

"""

        content += f"""
*Generated by EduBrief on {data.get("generation_date", "N/A")}*
*Model: {data.get("model_info", "N/A")}*
"""
        return content

    def _render_generic_fallback(self, data: Dict[str, Any]) -> str:
        """Generic fallback rendering"""
        return f"""# Generated Content

{data.get("content", "No content available")}

---

*Generated by EduBrief on {data.get("generation_date", "N/A")}*
*Model: {data.get("model_info", "N/A")}*
"""

    def has_template(self, content_type: str) -> bool:
        """Check if a template exists for the given content type"""
        template_file = self.templates_dir / f"{content_type}.md"
        return template_file.exists()

    def list_templates(self) -> List[str]:
        """List all available templates"""
        templates = []
        for file in self.templates_dir.glob("*.md"):
            templates.append(file.stem)
        return sorted(templates)
