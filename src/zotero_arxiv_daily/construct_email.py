from .protocol import Paper
import datetime
import json
import math
from urllib.parse import quote


framework = """
<!DOCTYPE HTML>
<html>
<head>
  <style>
    .star-wrapper {
      font-size: 1.3em; /* 调整星星大小 */
      line-height: 1; /* 确保垂直对齐 */
      display: inline-flex;
      align-items: center; /* 保持对齐 */
    }
    .half-star {
      display: inline-block;
      width: 0.5em; /* 半颗星的宽度 */
      overflow: hidden;
      white-space: nowrap;
      vertical-align: middle;
    }
    .full-star {
      vertical-align: middle;
    }
  </style>
</head>
<body>

<div>
    __CONTENT__
</div>

<br><br>
<div>
To unsubscribe, remove your email in your Github Action setting.
</div>

</body>
</html>
"""

def get_empty_html():
  block_template = """
  <table border="0" cellpadding="0" cellspacing="0" width="100%" style="font-family: Arial, sans-serif; border: 1px solid #ddd; border-radius: 8px; padding: 16px; background-color: #f9f9f9;">
  <tr>
    <td style="font-size: 20px; font-weight: bold; color: #333;">
        No Papers Today. Take a Rest!
    </td>
  </tr>
  </table>
  """
  return block_template

def get_add_to_zotero_button(doi:str=None, page_url:str=None) -> str:
    if not doi or not page_url:
        return ''
    href = f"{page_url}?doi={quote(doi, safe='')}"
    return f'<a href="{href}" style="display: inline-block; text-decoration: none; font-size: 14px; font-weight: bold; color: #fff; background-color: #5cb85c; padding: 8px 16px; border-radius: 4px; margin-left: 8px;">Add to Zotero</a>'

def get_block_html(title:str, authors:str, rate:str, tldr:str, pdf_url:str, affiliations:str=None, doi:str=None, add_to_zotero_page_url:str=None):
    block_template = """
    <table border="0" cellpadding="0" cellspacing="0" width="100%" style="font-family: Arial, sans-serif; border: 1px solid #ddd; border-radius: 8px; padding: 16px; background-color: #f9f9f9;">
    <tr>
        <td style="font-size: 20px; font-weight: bold; color: #333;">
            {title}
        </td>
    </tr>
    <tr>
        <td style="font-size: 14px; color: #666; padding: 8px 0;">
            {authors}
            <br>
            <i>{affiliations}</i>
        </td>
    </tr>
    <tr>
        <td style="font-size: 14px; color: #333; padding: 8px 0;">
            <strong>Relevance:</strong> {rate}
        </td>
    </tr>
    <tr>
        <td style="font-size: 14px; color: #333; padding: 8px 0;">
            <strong>TLDR:</strong> {tldr}
        </td>
    </tr>

    <tr>
        <td style="padding: 8px 0;">
            <a href="{pdf_url}" style="display: inline-block; text-decoration: none; font-size: 14px; font-weight: bold; color: #fff; background-color: #d9534f; padding: 8px 16px; border-radius: 4px;">PDF</a>{add_to_zotero_button}
        </td>
    </tr>
</table>
"""
    add_to_zotero_button = get_add_to_zotero_button(doi, add_to_zotero_page_url)
    return block_template.format(title=title, authors=authors,rate=rate, tldr=tldr, pdf_url=pdf_url, affiliations=affiliations, add_to_zotero_button=add_to_zotero_button)

def get_stars(score:float):
    full_star = '<span class="full-star">⭐</span>'
    half_star = '<span class="half-star">⭐</span>'
    low = 6
    high = 8
    if score <= low:
        return ''
    elif score >= high:
        return full_star * 5
    else:
        interval = (high-low) / 10
        star_num = math.ceil((score-low) / interval)
        full_star_num = int(star_num/2)
        half_star_num = star_num - full_star_num * 2
        return '<div class="star-wrapper">'+full_star * full_star_num + half_star * half_star_num + '</div>'


def format_authors(author_list:list[str], max_authors:int=15) -> str:
    """Join author names, eliding the middle when there are more than max_authors.

    The truncated form keeps the first max_authors-2 names and the last 2 names.
    """
    if max_authors is None or len(author_list) <= max_authors:
        return ', '.join(author_list)
    head = max(max_authors - 2, 1)
    return ', '.join(author_list[:head] + ['...'] + author_list[-2:])


def render_email(papers:list[Paper], add_to_zotero_page_url:str=None, max_authors:int=15) -> str:
    parts = []
    if len(papers) == 0 :
        return framework.replace('__CONTENT__', get_empty_html())
    
    for p in papers:
        #rate = get_stars(p.score)
        rate = round(p.score, 1) if p.score is not None else 'Unknown'
        authors = format_authors(list(p.authors), max_authors)
        if p.affiliations is not None:
            affiliations = p.affiliations[:5]
            affiliations = ', '.join(affiliations)
            if len(p.affiliations) > 5:
                affiliations += ', ...'
        else:
            affiliations = 'Unknown Affiliation'
        parts.append(get_block_html(p.title, authors, rate, p.tldr, p.pdf_url, affiliations, p.doi, add_to_zotero_page_url))

    content = '<br>' + '</br><br>'.join(parts) + '</br>'
    return framework.replace('__CONTENT__', content)


PAPERS_JSON_SCHEMA_VERSION = 1

def render_papers_json(papers:list[Paper]) -> str:
    """Serialize the papers of an email as JSON, for programs that read the email.

    The attachment carries the same papers as the HTML body, in the same order.
    """
    payload = {
        "schema_version": PAPERS_JSON_SCHEMA_VERSION,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "papers": [
            {
                "source": p.source,
                "title": p.title,
                "authors": list(p.authors) if p.authors else [],
                "abstract": p.abstract,
                "url": p.url,
                "pdf_url": p.pdf_url,
                "doi": p.doi,
                # generate_tldr stores the abstract in tldr when the LLM request
                # fails. Report that case as a missing TLDR.
                "tldr": None if p.tldr_error else p.tldr,
                "affiliations": list(p.affiliations) if p.affiliations else None,
                "score": float(p.score) if p.score is not None else None,
            }
            for p in papers
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)
