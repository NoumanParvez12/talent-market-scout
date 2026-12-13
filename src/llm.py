import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq

from src.schemas import ParsedRequest

load_dotenv()

MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")

SYSTEM = """You read a hiring request and fill in the fields.
- role: the job title. Leave it empty if none is given.
- location: the place as the user wrote it.
- country: a two-letter code from this list: in, us, gb, au, ca, de, fr, nl, pl, br, za. Fill it only if the location makes it clear (Bangalore means in, Texas means us). Otherwise leave it empty.
- is_clear: true only if the role is specific and the country is known.
  'Data Analyst' is specific. 'Engineer' is not, because it could be software, civil or mechanical.
- questions: if is_clear is false, write 1 to 3 short questions about what is missing or ambiguous.
The text may also contain earlier questions with the user's answers. Use them.
Do not guess missing details."""


def get_parser():
    model = ChatGroq(model=MODEL, temperature=0)
    structured = model.with_structured_output(ParsedRequest)

    def parse_request(text):
        return structured.invoke([("system", SYSTEM), ("human", text)])

    return parse_request


def get_chat_model():
    return ChatGroq(model=MODEL, temperature=0)