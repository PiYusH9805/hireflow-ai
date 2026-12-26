"""One bounded repair attempt; never silently accept an invalid model result."""
from hireflow.schemas.resumes import WorkflowError
import json


def validated_call(call, role, prompt, payload, schema, validate):
    total_tokens = 0
    for attempt in (1, 2):
        output = None
        try:
            output, metadata = call(role, prompt, payload, schema)
            total_tokens += metadata.get('tokens') or 0
            validate(output)
            return output, {**metadata, 'validation_attempts': attempt, 'tokens': total_tokens}
        except WorkflowError as error:
            if attempt == 2:
                raise
            payload = json.dumps({'original_input': payload,
                                  'previous_output_untrusted': output.model_dump() if output is not None else getattr(error, 'validation_output', None),
                                  'validation_error': str(error)}, ensure_ascii=False)
            prompt += '''\nA previous attempt failed validation. Rebuild carefully from the original sources.
Every quote MUST be a contiguous, character-for-character substring of the selected
source block. Do NOT remove words, add labels, paraphrase or combine separated words.
For example, source "Skills: Python and SQL." allows quote "Python and SQL" or "SQL",
but NOT "Skills: SQL". Use the source block ID, never a chunk ID. All non-unverified
assessments and all facts need valid evidence. Cover each supplied criterion exactly once.
If a claim cannot be supported, omit that fact or mark the criterion unverified.'''
