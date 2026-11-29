using Microsoft.Win32;
using Wootc.Shell.Core;

namespace Wootc.Shell;

// Machine policy only: HKLM\SOFTWARE\Policies\<policyKey> in the 64-bit view.
// HKCU is never read. A missing key is no policy.
internal sealed class RegistryPolicySource : IPolicySource
{
    private readonly RegistryKey? key;

    private RegistryPolicySource(RegistryKey? key) => this.key = key;

    public static OrganizationPolicy ReadMachinePolicy(string policyKey)
    {
        using var hive = RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, RegistryView.Registry64);
        using var key = hive.OpenSubKey(OrganizationPolicy.RegistryPath(policyKey));
        return OrganizationPolicy.Read(new RegistryPolicySource(key));
    }

    public object? Value(string subkey, string name)
    {
        if (key is null) return null;
        if (subkey.Length == 0) return key.GetValue(name, null, RegistryValueOptions.DoNotExpandEnvironmentNames);
        using var child = key.OpenSubKey(subkey);
        return child?.GetValue(name, null, RegistryValueOptions.DoNotExpandEnvironmentNames);
    }

    public IReadOnlyList<object> Values(string subkey)
    {
        using var child = key?.OpenSubKey(subkey);
        if (child is null) return [];
        return child.GetValueNames()
            .Select(name => child.GetValue(name, null, RegistryValueOptions.DoNotExpandEnvironmentNames))
            .OfType<object>().ToArray();
    }
}
