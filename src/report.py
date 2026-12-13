def to_markdown(brief):
    lines = ["# Market brief: " + brief.role + ", " + brief.location, "", "## Summary", brief.summary, "",
             "## Insights"]
    for insight in brief.insights:
        lines.append("- " + insight.text + " (confidence: " + insight.confidence
                     + ", postings behind it: " + str(insight.postings_behind) + ")")
    lines.append("")
    lines.append("## Recommendations")
    lines.append("- Suggested job title: " + brief.recommendations.job_title)
    lines.append("- Salary band: " + brief.recommendations.salary_band)
    lines.append("- Skills to lead the job description with: " + ", ".join(brief.recommendations.top_skills))
    lines.append("")
    lines.append("## Hiring outlook: " + brief.hiring_outlook)
    lines.append(brief.outlook_reason)
    lines.append("")
    lines.append("## Run notes")
    for note in brief.run_notes:
        lines.append("- " + note)
    return "\n".join(lines)