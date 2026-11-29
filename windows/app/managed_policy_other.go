//go:build !windows

package main

import "fmt"

// Group Policy exists only on Windows: every other OS has no policy key.
func readPolicyKey(string) (rawPolicyKey, bool, error) { return rawPolicyKey{}, false, nil }

// The PasswordFile ACL check needs a Windows security descriptor. Refuse
// rather than read a file whose readers cannot be proven.
func readProtectedPasswordFile(string) (string, error) {
	return "", fmt.Errorf("a password file can be checked only on Windows; use --password-stdin")
}

// A dev box has no signed-in-user gate (checkSystem is a no-op here too).
func installerAccountCheck() (string, error) { return "", nil }
