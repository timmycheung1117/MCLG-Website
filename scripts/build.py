"""Build the public site from a signed MCLG release. Only explicitly listed assets are included."""
from pathlib import Path
import base64, hashlib, html, json, re, zipfile, os, sys
os.chdir(Path(__file__).resolve().parents[1])
import argparse, tempfile, shutil
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--mac-version", help="Record a new signed macOS release")
parser.add_argument("--stage", type=Path, help="Existing public Sites checkout")
parser.add_argument("--archive", type=Path, help="Optional ZIP outside the deployment")
args = parser.parse_args()
root = Path(os.environ.get("MCLG_RELEASES", "../releases")).resolve()
settings = Path("data/releases.json")
config = json.loads(settings.read_text())
def release(platform, number):
    if not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){1,2}", number):
        raise ValueError("Invalid release number")
    folder = root / platform / number
    if folder.resolve() != folder:
        raise ValueError("Refusing redirected release folder")
    return folder
mac = release("macOS", args.mac_version or config["macOS"])
legacy = release("iOS", config["legacy"])
base = release("iOS", config["horizon"])
temp = tempfile.TemporaryDirectory(dir=".")
site = Path(temp.name)/"output"
site.mkdir()
for name in ["latest.txt", "notes.txt", "MCLG.jar"]:
    if (mac/name).is_symlink(): raise ValueError(name)
    shutil.copyfile(mac/name, site/name)
version,digest,signature=(site/"latest.txt").read_text().splitlines()
if not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){1,2}",version):raise ValueError("Invalid version")
if version != mac.name: raise ValueError("Wrong release directory")
jar=(site/"MCLG.jar").read_bytes()
if hashlib.sha256(jar).hexdigest()!=digest:raise ValueError("JAR mismatch")
notes=(site/"notes.txt").read_text().split("\n",1)[1]
with zipfile.ZipFile(site/"MCLG.jar") as archive:
    if archive.read("changes.txt").decode()!=notes or not notes.startswith("MCLG "+version+"\n"):raise ValueError("Notes mismatch")
history=Path("data/history.json")
records=json.loads(history.read_text())
records[version]=[x.strip().lstrip("•- ") for x in notes.splitlines()[1:] if x.strip()]
if not records[version]:raise ValueError("Missing release notes")
versions=sorted(records,key=lambda v:tuple(map(int,v.split("."))),reverse=True)
if versions[0]!=version:raise ValueError("Cannot downgrade website")
def entry(v):
    items="".join("<li>"+html.escape(t)+"</li>" for t in records[v])
    title="MCLG "+html.escape(v)
    if v==version:return f"<h2>{title}</h2><ul>{items}</ul>"
    return f"<details><summary>{title}</summary><ul>{items}</ul></details>"
page=(Path("src/index.html").read_text()
      .replace("{{STYLE}}", Path("src/css/style.css").read_text())
      .replace("{{SCRIPT}}", Path("src/js/download.js").read_text())).replace("{{VERSION}}",version).replace("{{HISTORY}}","".join(map(entry,versions)))
ipa=(legacy/"MCLG-iOS-0.1.ipa").read_bytes()
for name in ("alipay","wechat"):
    image=Path("assets",name+".jpg").read_bytes()
    page=page.replace("{{"+name.upper()+"}}",base64.b64encode(image).decode("ascii"))
page=page.replace("{{JAR_SHA}}",digest).replace("{{JAR_MB}}",f"{len(jar)/1048576:.2f}").replace("{{OLD_MB}}",f"{len(ipa)/1048576:.1f}")
sha=hashlib.sha256(ipa).hexdigest()
if sha!="f96502ab722153d390f98fbb181d1c39cab3513d3e4820afbe96e5ca78fcc3fd":raise ValueError("Unexpected iOS build")
page=page.replace("{{IPA_SHA}}",sha).replace("{{IPA_SIZE}}",str(len(ipa)))
iosfiles=["ios-0.1-%d.bin"%i for i in range(4)]
for i,n in enumerate(iosfiles):
    (site/n).write_bytes(ipa[len(ipa)*i//4:len(ipa)*(i+1)//4])
fabric="MCLG-Fabric-1.16.5.zip"
pack=(legacy/fabric).read_bytes()
if hashlib.sha256(pack).hexdigest()!="7b4ac150a9fdf696c8b5c4e008a3786134e14981e90d2775229b7748b5a9fb68":raise ValueError("Unexpected Fabric preset")
(site/fabric).write_bytes(pack)
for folder, names in [(legacy, ["MCLG-iOS-0.1.ipa", fabric]), (base, ["MCLG-Horizon.ipa", "release.sha256"])]:
    if any((folder/name).is_symlink() for name in names):raise ValueError("Unexpected link")
payload=(base/"MCLG-Horizon.ipa").read_bytes()
checksum=hashlib.sha256(payload).hexdigest()
if checksum!=config["horizon_sha256"] or checksum!=(base/"release.sha256").read_text().strip():raise ValueError("Horizon IPA mismatch")
chunk=18*1024*1024
parts=[payload[i:i+chunk] for i in range(0,len(payload),chunk)]
for i,part in enumerate(parts):
    name="horizon-0.2-%d.bin"%i
    (site/name).write_bytes(part)
    iosfiles.append(name)
import plistlib
with zipfile.ZipFile(base/"MCLG-Horizon.ipa") as z:
    for member in z.namelist():
        path=Path(member)
        if path.suffix.lower() in {".jar",".json",".hmod",".p12",".pem",".mobileprovision"} or set(path.parts) & {"LocalInstall","assets","OfflineProfiles",".private","local-only"}:
            raise ValueError("Private material is not allowed in a public IPA")
    preset=plistlib.loads(z.read("Payload/MCLG.app/Info.plist")).get("MicrosoftClientId")
login="" if preset else "先填写已获 Minecraft 登录许可的 Microsoft 公共客户端 ID。"
for key,value in {"H_SHA":checksum,"H_COUNT":len(parts),"H_MB":round(len(payload)/1e6),"H_SIZE":len(payload),"H_LOGIN":login}.items():
    page=page.replace("{{"+key+"}}",str(value))
if 'href="MCLG.jar" download="MCLG.jar"' not in page or digest not in page or re.search(r"\.dmg\b",page,re.I):
    raise ValueError("Mac download must be the verified MCLG.jar")
(site/"index.html").write_text(page)
for name in ["home.png","skin.png","detail.png","MCLG.png"]:
    src = Path("assets", "icons" if name=="MCLG.png" else "screenshots", name)
    shutil.copyfile(src, site/name)
files = ["MCLG.jar","latest.txt","notes.txt","index.html","MCLG.png","home.png","skin.png","detail.png"]+iosfiles+[fabric]
if set(files) != {p.name for p in site.iterdir()}:
    raise ValueError("Unexpected output")
if args.archive:
    with zipfile.ZipFile(args.archive, "w", zipfile.ZIP_DEFLATED) as output:
        for name in files:
            output.write(site/name, name, compress_type=zipfile.ZIP_STORED if name.endswith(".bin") else zipfile.ZIP_DEFLATED)
if args.stage:
    checkout = args.stage.resolve(strict=True)
    dest = checkout/"dist"
    hosting = json.loads((checkout/".openai/hosting.json").read_text())
    expected = os.environ.get("MCLG_PUBLIC_PROJECT")
    if not expected or hosting.get("project_id") != expected:
        raise ValueError("Check the public project ID")
    # Retire only the known 2.8.8 disk image from the verified public checkout.
    if dest.is_symlink() or not dest.is_dir():
        raise ValueError("Review deployment directory")
    retired=dest/"MCLG.dmg"
    for path in dest.iterdir():
        if path.is_symlink() or not path.is_file() or (path.name not in files and path!=retired):
            raise ValueError("Review unexpected deployment files")
    if retired.exists():
        if hashlib.sha256(retired.read_bytes()).hexdigest()!="b2bb1fb416d266f2feb63ce6354912f9f23f4498b935010a42905ff26eeff9f4":
            raise ValueError("Unexpected disk image, review before removal")
        retired.rename(Path(temp.name)/"retired.dmg")
    for name in files:
        path = dest/name
        if not path.exists() or path.read_bytes() != (site/name).read_bytes():
            shutil.copyfile(site/name, path)
dest = Path("dist")
if dest.is_symlink(): raise ValueError("Refusing linked dist")
if dest.exists(): dest.rename(Path(temp.name)/"previous")
site.rename(dest)
temp.cleanup()
if args.mac_version:
    config["macOS"] = version
    config.pop("dmg_sha256",None)
    settings.write_text(json.dumps(config, indent=2)+"\n")
    history.write_text(json.dumps(records, ensure_ascii=False, indent=2)+"\n")
print(version, digest, len(files), "public files")
