# Use the project-local SDK after an offline install or an explicitly selected SDK.
ezd_select_dotnet() {
	ezd_sdk_root=${EZD_DOTNET_ROOT:-"$1/.build/dotnet"}
	if [ ! -x "$ezd_sdk_root/dotnet" ]; then
		ezd_sdk_root="$1/.build/dotnet"
	fi
	if [ ! -x "$ezd_sdk_root/dotnet" ] && ! command -v dotnet >/dev/null 2>&1; then
		ezd_sdk_root="$HOME/.dotnet"
	fi
	if [ -x "$ezd_sdk_root/dotnet" ]; then
		DOTNET_ROOT=$(CDPATH= cd -- "$ezd_sdk_root" && pwd -P)
		PATH="$DOTNET_ROOT:$PATH"
		export DOTNET_ROOT PATH
	fi
}
