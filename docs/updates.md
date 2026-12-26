# Updates

Two things keep Frentani up to date with no one at the keyboard.

1. **Ubuntu updates GNOME Shell.** The package rebuilds its Shell files from the installed one. If a place it
   patches is gone, you log into Ubuntu's look and a notification says which place was not found.
2. **We update Frentani.** A tag like `v0.1.1` publishes a signed apt repository; `apt upgrade` picks it up.

A weekly workflow (`compatibility`) runs the patch check against the next Ubuntu packages, so a breakage
shows up before the update reaches you. You can run the same check at home:

```bash
python3 -B frentani/strumenti/costruisci.py --verifica
```

## Setting up the repository (maintainer, once)

Create a signing key used only for this repository. CI cannot type a passphrase, so it has none:
keep it out of any other use.

```bash
gpg --quick-gen-key "Frentani apt <noreply@github.com>" ed25519 sign never
```

Leave the passphrase empty when asked, then store the private key as a repository secret:

```bash
gpg --armor --export-secret-keys "Frentani apt" | gh secret set APT_KEY
```

In the repository settings set **Pages → Source** to **GitHub Actions**. Publish with:

```bash
git tag v0.1.1 && git push origin v0.1.1
```

## Following the repository (user, once)

These work only after the maintainer has published a first release.

```bash
sudo curl -fsSL -o /usr/share/keyrings/frentani.gpg https://freddyruf.github.io/The-Frentani-GNOME/frentani.gpg
```

```bash
echo "deb [signed-by=/usr/share/keyrings/frentani.gpg] https://freddyruf.github.io/The-Frentani-GNOME/ ./" | sudo tee /etc/apt/sources.list.d/frentani.list
```

```bash
sudo apt update && sudo apt install desktop-frentani
```
