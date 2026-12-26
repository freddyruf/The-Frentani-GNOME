#!/bin/sh
# archivio.sh PACKAGES_DIR OUT_DIR [GPG_KEY_ID]: a flat apt repository, signed when a key is given.
set -eu
mkdir -p "$2"
cp "$1"/*.deb "$2"/
cd "$2"
apt-ftparchive packages . > Packages
gzip -9kf Packages
apt-ftparchive -o APT::FTPArchive::Release::Origin=Frentani -o APT::FTPArchive::Release::Label=Frentani release . > ../Release.tmp
mv ../Release.tmp Release
[ $# -ge 3 ] || exit 0
gpg --batch --yes --local-user "$3" --clearsign -o InRelease Release
gpg --batch --yes --local-user "$3" -abs -o Release.gpg Release
gpg --batch --export "$3" > frentani.gpg
