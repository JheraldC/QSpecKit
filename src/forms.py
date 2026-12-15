from pydantic import BaseModel,ConfigDict,Field,TypeAdapter
from typing import Literal,Annotated,Union
from contract import ising,check,hashobj

class Form(BaseModel):
    model_config=ConfigDict(strict=True,extra='forbid',allow_inf_nan=False,str_strip_whitespace=True)
Text=Annotated[str,Field(min_length=1,max_length=1000)]
class Rule(Form):
    id:Text
    source:Text
    predicate:Text
    unit:Text
    kind:Literal['hard','objective','metric']
    test:Text
    counterexample:Text
class Spec(Form):
    action:Literal['spec']
    rules:list[Rule]
    assumptions:list[Text]
    open_questions:list[Text]
    order:list[Text]
class Qubo(Form):
    schema_:Literal['qubo-v1']=Field(alias='schema')
    ids:list[Text]=Field(min_length=4,max_length=4)
    constant:int|float
    linear:list[int|float]=Field(min_length=4,max_length=4)
    quadratic:list[list[int|float]]=Field(max_length=6)
    def as_source(self,case):
        raw=self.model_dump(by_alias=True)
        check(self.ids==case['ids'],'order')
        ising(raw)
        return raw
class Task(Form):
    id:Text
    needs:list[Text]
    rules:list[Text]
    output:Text
    test:Text
class Plan(Form):
    action:Literal['plan']
    terms:dict[str,Text]
    tasks:list[Task]
    review:Text
    critical:list[Text]
    model:Qubo
    def validate_tasks(self,ids):
        seen=set()
        covered=set()
        for t in self.tasks:
            check(t.id not in seen and set(t.needs)<=seen and set(t.rules)<=ids,'dependency')
            covered.update(t.rules)
            seen.add(t.id)
        check(set(self.terms)==covered==ids and not self.critical,'coverage')
class Submit(Form):
    action:Literal['submit']
    model:Qubo
class Find(Form):
    action:Literal['diagnose']
    bug_type:Literal['semantic_deviation','structural_error','other','gate_overuse_misuse','deprecated_syntax']
    rule:Text
    location:Text
    symptom:Text
    evidence:list[Text]=Field(min_length=1)
    cause:Text
    change:Text
    regression:Text
class Stop(Form):
    action:Literal['stop']
    reason:Literal['AMBIGUOUS','CONFLICT','BLOCKED']
    detail:Text
TYPES=[Spec,Plan,Submit,Find,Stop]
def parse(data):
    return TypeAdapter(Annotated[Union[Spec,Plan,Submit,Find,Stop],Field(discriminator='action')]).validate_python(data)
