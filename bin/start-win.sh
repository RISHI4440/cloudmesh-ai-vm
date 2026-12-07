#!/usr/bin/env bash
set -e

# --- CONFIGURATION ---
VM_NAME="Win11-Auto"
ISO_PATH="$HOME/Downloads/Win11_24H2_English_Arm64.iso" # Update to your ISO path
VM_USER="admin"
VM_PASS="Password123!"
DISK_SIZE_MB=65536 # 64 GB
RAM_MB=8192        # 8 GB
CPUS=4

# Auto-detect Apple Silicon vs Intel Mac
ARCH=$(uname -m)
if [[ "$ARCH" == "arm64" ]]; then
  OS_TYPE="Windows11_arm64"
else
  OS_TYPE="Windows11_64"
fi

# 1. Create and register the VM
VBoxManage createvm --name "$VM_NAME" --ostype "$OS_TYPE" --register

# 2. Configure CPU, RAM, EFI, TPM 2.0, Graphics, and VirtIO Network
VBoxManage modifyvm "$VM_NAME" \
  --memory "$RAM_MB" \
  --cpus "$CPUS" \
  --firmware efi \
  --tpm-type 2.0 \
  --graphicscontroller vboxsvga \
  --vram 128 \
  --nic1 nat \
  --nictype1 virtio

# 3. Enroll default Secure Boot certificates and enable Secure Boot (VirtualBox 7.2 syntax)
VBoxManage modifynvram "$VM_NAME" enrollmssignatures
VBoxManage modifynvram "$VM_NAME" enrollorclpk
VBoxManage modifynvram "$VM_NAME" secureboot --enable

# 4. Create virtual hard drive and storage controller
VM_DIR=$(dirname "$(VBoxManage showvminfo "$VM_NAME" --machinereadable | grep '^CfgFile=' | cut -d'"' -f2)")
VDI_PATH="$VM_DIR/$VM_NAME.vdi"

VBoxManage createmedium disk --filename "$VDI_PATH" --size "$DISK_SIZE_MB" --format VDI
VBoxManage storagectl "$VM_NAME" --name "SATA" --add sata --controller IntelAhci
VBoxManage storageattach "$VM_NAME" --storagectl "SATA" --port 0 --device 0 --type hdd --medium "$VDI_PATH"

# 5. Configure Unattended Install (skips activation prompt via generic Pro key)
VBoxManage unattended install "$VM_NAME" \
  --iso="$ISO_PATH" \
  --user="$VM_USER" \
  --full-user-name="$VM_USER" \
  --user-password="$VM_PASS" \
  --key="W269N-WFGWX-YVC9B-4J6C9-T83GX" \
  --image-index=6 \
  --install-additions \
  --time-zone="UTC"

# 6. Start VM headless and send a keypress after 3s to bypass "Press any key to boot from CD"
VBoxManage startvm "$VM_NAME" --type headless
sleep 3
VBoxManage controlvm "$VM_NAME" keyboardputscancode 39 b9

echo "VM '$VM_NAME' is installing in the background."
