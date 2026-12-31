# CSE348 Assignment: bank network

| File | Use |
|---|---|
| `BankNetwork.ptbuilder.js` | Builds and configures the whole network inside Cisco Packet Tracer. You then save it as your `.pkt`. |
| `Assignment_Answers.pdf` | Answers to Questions 1-5, within the page limits. Copy by hand and fill in the "Observed" columns. |
| `configs/` | The same device configurations as text, for pasting by hand if needed. |
| `tools/` | Generator and checks. You do not need these. |

**Not yet run in real Packet Tracer.** The script was checked against a simulated one, and the ACL results were calculated. Do the tests below before you submit.

## Create your .pkt file

1. Download `Builder.pts` from <https://github.com/kimmknight/PTBuilder> (a free third-party Packet Tracer extension).
2. In Packet Tracer 8.2 or newer: **Extensions > Scripting > Configure PT Script Modules > Add...** and choose `Builder.pts`. Restart Packet Tracer if the menu in step 4 is missing.
3. Open a new, empty file.
4. **Extensions > Builder Code Editor**. Delete any text there, paste all of `BankNetwork.ptbuilder.js`, and click **Run**. The window may freeze for a few minutes.
5. If a message says some steps need attention, note the devices named. For an IOS device, open its CLI and paste `configs/<device>.txt`. Anything else can be fixed in its Config tab.
6. Wait about a minute until the link lights are green.
7. **File > Save As > YourID.pkt**.

Run the script only once per file. Passwords: user `admin`, password and enable secret `Bank@348`.

## Finish the wireless part (Question 4)

The access points have bank SSIDs but the laptops still use "Default", so they start disconnected. That is Problem 1 in the answers.

1. On each laptop: **Config > Wireless0**, set the SSID: `BANK-STAFF` (LAP-HO-STAFF), `BANK-GUEST` (LAP-HO-GUEST), `BANK-BR1` (LAP-BR1). Set IP configuration to DHCP.
2. On each AP: **Config > Port 1**, choose WPA2-PSK and a pass phrase. The laptop drops (Problem 2). Set the same on the laptop.
3. For Problem 3, on BR1-SW set `interface Fa0/20` to `switchport access vlan 1`, renew the address on LAP-BR1, then return it to `vlan 40`.

## Test

Do the tests in the Question 2, 3 and 4 tables and write what you see under "Observed". The first ping may lose one or two packets while ARP resolves, so repeat it.

To show redundancy: ping 172.31.61.130 from BR1-TELLER, shut `Gi0/0` on BR1-R, wait a minute, and ping again. It should use the backup link.

The SDN controller has its address set, but its web setup (first user, device discovery) must be done by hand: open `http://172.31.61.157` from HO-IT1.
