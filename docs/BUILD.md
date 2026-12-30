# 빌드 방법

글꼴 파일과 원본 ROM은 저장소에 없으므로 아래처럼 준비합니다.

## 준비
- Python 3.11 이상, Pillow
- 원본 `Power Pro GB (Japan) (Rev 1) (SGB Enhanced).gb`(README의 해시와 일치)를 `tools/jp.gb`로 복사합니다.
- `tools/font/`에 `Galmuri7.bdf`, `Galmuri11-Condensed.bdf`, `Galmuri9.ttf`, `Galmuri11.ttf`, `Galmuri11-Bold.ttf`, `Galmuri14.ttf`를 둡니다.

## 순서
1. `cd tools`
2. `python build.py` → `tools/ko.gb`를 만듭니다. MD5가 README의 결과 ROM과 같아야 합니다. (윈도우에서 글자 오류가 나면 `PYTHONUTF8=1`을 설정합니다.)
3. 차분 파일: `xdelta3 -e -0 -S none -f -s jp.gb ko.gb Power_Pro_GB_KO_v1.0.xdelta`

## 파일
- `ko/ui.txt` — 번역한 문구(위치와 한국어), `ko/names.txt` — 선수 이름
- `build.py` — 전체 빌드(한글 표시 루틴 포함), `ime.py` — 조합형 이름 자판, `asm.py` — 간단한 SM83 어셈블러
- `pics.py` — 그림 글자, `sgbk.py` — SGB 테두리(바탕은 원본 ROM에서 읽음)
- `ext.py`, `gx.py` — 원본 문구·그림 해석과 압축 풀기, `gbdis.py`, `lst.py` — SM83 디스어셈블러
