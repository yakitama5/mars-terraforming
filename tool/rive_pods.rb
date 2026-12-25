# rive_native 0.1.11 は初回だけ dart run を呼ぶ。Xcode の開始位置は
# ios/Pods または macos/Pods なので、pubspec.yaml がある階層に移動する。
def configure_rive_native_setup(target)
  return unless target.name == 'rive_native'

  target.shell_script_build_phases.each do |phase|
    next unless phase.shell_script.include?('rive_native:setup')

    change_directory = 'cd "${PODS_ROOT:?}/../.." || exit 1'
    next if phase.shell_script.include?(change_directory)

    phase.shell_script = "#{change_directory}\n#{phase.shell_script}"
  end
end
