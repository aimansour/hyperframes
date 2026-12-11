set -euo pipefail
get_source() {
  curl -fsSL --retry 3 "https://codeload.github.com/$1/tar.gz/$2" -o source.tar.gz
  mkdir source
  tar -xzf source.tar.gz --strip-components=1 -C source
}
case "$RUNTIME" in
  crispasr)
    curl -fsSL --retry 3 https://github.com/CrispStrobe/CrispASR/releases/download/v0.8.59/crispasr-macos-arm64.tar.gz -o release.tar.gz
    test "$(stat -f%z release.tar.gz)" = 19361740
    echo 'ca9f6356d01b288672d8ab2c7ecedbd8b7e87f2ed03ea31ed1aed735652dba08  release.tar.gz' | shasum -a 256 -c -
    tar xzf release.tar.gz crispasr-macos-arm64/crispasr crispasr-macos-arm64/libc2pa_c.dylib
    ;;
  transformers-js)
    get_source huggingface/transformers.js 2e8e114b990592b9a1ccc229d2d19e27f8121606
    npm install --prefix tools pnpm@10.28.1 --no-audit --no-fund
    (cd source && ../tools/node_modules/.bin/pnpm install --frozen-lockfile --filter @huggingface/transformers... --ignore-scripts)
    ;;
  mlx-audio)
    wheel=mlx_audio-0.6.10-py3-none-any.whl
    curl -fsSL --retry 3 "https://files.pythonhosted.org/packages/e4/1d/4e1476463304e25151fc8a9435ca8f06e0e4034d47dcfb3837756e364c82/$wheel" -o "$wheel"
    test "$(stat -f%z "$wheel")" = 2871043
    echo "8c98f8107a513e2a7de7a8ac0ad8d580e7683c9fa9c3afe714884da365303716  $wheel" | shasum -a 256 -c -
    python -m pip install --disable-pip-version-check 'mlx==0.32.4' "./$wheel[stt]"
    ;;
  fluidaudio)
    get_source FluidInference/FluidAudio 21da845be254c736aa7f02e68e0b5e129f8deb6f
    (cd source && swift build -c release --product fluidaudiocli --jobs 3)
    ;;
esac
