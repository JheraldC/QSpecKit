"""QBugLM structured prompts adapted to source-level repair. No LLM call."""
from contract import *
import runpy
def diagnostic_prompt():
    src=ROOT/'original/vendor/bug/packages/agent/src/qbuglm_agent/agents/prompts.py'
    check(sha(src.read_bytes())==read(ROOT/'original/sha256.json')[src.relative_to(ROOT/'original').as_posix()],'prompt checksum')
    finder,fixer,*_=runpy.run_path(str(src))['_build_prompt_dicts']()
    find=finder['structured'].replace('OpenQASM 3.0 circuit','source QUBO model').replace('circuit code','model')
    find=find.split('## Output Format')[0]
    fix=fixer['structured'].replace('OpenQASM 3.0 circuit','source QUBO model').replace('mutated circuit using the read_qasm_file tool','submitted model').replace('Write the corrected circuit using the write_qasm_file tool','Propose the source change and regression now. Submit the corrected model in the next planning turn.')
    return find+'\n'+fix+'\nUsa el JSON diagnose. Localiza el término y el requisito. Cita controles fallidos. Conserva el QASM original.'
