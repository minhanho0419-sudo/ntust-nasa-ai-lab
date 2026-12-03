from pathlib import Path
from hashlib import sha1, sha256
import subprocess,sys,json,tempfile,platform
from datetime import datetime
root=Path.cwd()
expected=json.loads(r'''{"AGENTS.md":"dcba9f2e66cf648d2924718f1f2e245ade337dc1","DECISIONS.md":"d98247b6ff9e197b488ffccea06e5591310fd549","ROADMAP.md":"bddc5cf0a5e24dd7313afd68b584ae26fb6eb4a6","WORK_ITEM.md":"53c5a02648325970dde711cdb1ab1e2727825679","reports/M2/data_dictionary.md":"d2e96e223d52b9223000726eeda69e5cb4629f9d","reports/M2/dataset_profile.json":"9baf44d561dead585fbb8f583bb4503f2a6ed7aa","reports/M2/execution_evidence.json":"79a2ee053b117f025639da633d3cc6e52f4d0836","reports/M2/local_trusted/data_contract.md":"2e0b79d669f5f7895de77ffa9766639d387162e5","reports/M2/local_trusted/dataset_profile.json":"e20e6be94ef589f46f6450dc0a76d9339b942871","reports/M2/local_trusted/execution_evidence.json":"4649259a443fd86fe1b7f14d9117a97b74f54d4a","reports/M2/local_trusted/manifest.json":"28e8912d56128d01ea743dd2ba85bb90cc59681d","reports/M2/local_trusted/quality_and_verification.md":"f3f28415d61ca6edcbecf76b231341ab507aa00c","reports/M2/local_trusted/query_example.json":"7d12654b66f356c741b30261a50847a84c81b09e","reports/M2/local_trusted/raw_index.json":"75112355c689593aa91a4481442f32f304fbd50e","reports/M2/local_trusted/train_u1_s02.csv":"8caf1b3f145ec8ecb15d16ebb9339f8e4f0831f0","reports/M2/local_trusted/train_u1_s02.svg":"ea63a427827d8939de6e120cb21059ab16b73101","reports/M2/local_trusted/train_u1_s09.csv":"f3c4b827ec8215d9c09d063a32c584391207df7a","reports/M2/local_trusted/train_u1_s09.svg":"82ce0b01d1e65a535355851861ebff517a88e775","reports/M2/local_trusted/train_u51_s02.csv":"b2a4d48637d02eb3dab1b7ecbf08ba9269f65abe","reports/M2/local_trusted/train_u51_s02.svg":"79f2319d43519a0991179e3038df7b68bc1a5a14","reports/M2/local_trusted/train_u51_s09.csv":"bfaf6d5bfddee260cd15b5cc64fac4da2c4cdb1f","reports/M2/local_trusted/train_u51_s09.svg":"fb684ce8e6094fa98e7a12ed975861e9ca275b1e","reports/M2/local_trusted/trend_observations.json":"a8163d31a3d5c044830c8cbebe3d9acb22f7b675","reports/M2/local_trusted/validation.json":"9bca3df378b8a82efdd65c06391a05e50e98c0a8","reports/M2/research_verification.md":"0817b87809932e9f347dc560e619cecb304d4295","reports/M2/run_local_revision.py":"2fb73a8f7725aa73418df6a716b6ce6593dcdb7e","reports/M2/source_and_profile.md":"4a94b6761363141c5f139d925fce90cbaa321299","reports/M2/verify_profile.py":"d35e70c9c8d785a9564546073bc8a7ac5fa1b2e3","scripts/m2_fd001_profile.py":"2cfd6b73945155934b87e34fb3fc1e93224796de"}''')
evidence={"work_item":"M2-RESEARCH-ACCEPTANCE-001","reviewed_commit":"0628c49e8389a60e83891fdf2b134e89e14ae01e","cwd":str(root),"python":platform.python_version(),"os":platform.platform(),"start":datetime.now().astimezone().isoformat(),"runs":[]}
def run(args):
    before=datetime.now().astimezone().isoformat()
    r=subprocess.run(args,capture_output=True,text=True,encoding="utf-8",errors="strict")
    evidence["runs"].append({"command":subprocess.list2cmdline(args),"start":before,"end":datetime.now().astimezone().isoformat(),"exit_code":r.returncode,"stdout":r.stdout,"stderr":r.stderr})
    return r
blob_checks={}
for name,want in expected.items():
    b=(root/name).read_bytes()
    actual=sha1(b"blob "+str(len(b)).encode()+bytes([0])+b).hexdigest()
    blob_checks[name]={"expected":want,"actual":actual,"match":actual==want}
evidence["blob_checks"]=blob_checks
assert all(v["match"] for v in blob_checks.values()),"local content differs from reviewed remote"
files=["train_FD001.txt","test_FD001.txt","RUL_FD001.txt"]
def hashes():
    return {name:sha256((root/"data/FD001"/name).read_bytes()).hexdigest() for name in files}
evidence["input_sha256_before"]=hashes()
evidence["git_status_explicit"]=run(["git","--work-tree",str(root),"status","--porcelain=v1"]).returncode
with tempfile.TemporaryDirectory(prefix="m2-acceptance-") as tmp:
    out=Path(tmp)
    r=run([sys.executable,"scripts/m2_fd001_profile.py","--data-dir","data/FD001","--output",str(out/"dataset_profile.json"),"--revision-dir",str(out)])
    assert r.returncode==0
    comparisons={}
    for f in sorted(out.iterdir()):
        original=root/"reports/M2/local_trusted"/f.name
        comparisons[f.name]={"sha256":sha256(f.read_bytes()).hexdigest(),"byte_identical":f.read_bytes()==original.read_bytes()}
    evidence["reproduction"]=comparisons
    assert len(comparisons)==14 and all(v["byte_identical"] for v in comparisons.values())
r=run([sys.executable,"reports/M2/verify_profile.py","data/FD001","reports/M2/local_trusted/dataset_profile.json","--revision-dir","reports/M2/local_trusted"])
assert r.returncode==0
evidence["input_sha256_after"]=hashes()
assert evidence["input_sha256_before"]==evidence["input_sha256_after"]
evidence["end"]=datetime.now().astimezone().isoformat()
evidence["worker_verification"]="COMPLETED"
print(json.dumps(evidence,ensure_ascii=False,indent=2))

