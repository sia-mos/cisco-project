# CSE348 Assignment: bank network

| File | Use |
|---|---|
| `BankNetwork.pkt` | The finished network. Open it in Packet Tracer **9.0.1 or newer**. |
| `BankNetwork_wireless_faults.pkt` | Same network with wireless faults, for doing Question 4. |
| `1_Assignment_Report.pdf` | Report for Questions 1-5, within the page limits (cover page not counted). Fill in your name, ID and the "Observed" columns. |
| `2_Implementation_Configuration_Guide.pdf` | Addressing, VLANs, routing, ACLs, firewall and all 17 device configurations, with every command explained. |
| `3_Viva_Preparation_Guide.pdf` | 95 viva questions in English with answers in Bangla. |
| `BankNetwork.ptbuilder.js`, `configs/` | Backup method, see the end. |
| `tools/` | Generators and checks. You do not need these. |

**Not yet opened in real Packet Tracer.** The files were generated with the community tool [lab-pkt](https://github.com/samu-jpg/lab-pkt) and checked by decoding them again. The test results in the PDFs are calculated, so do the tests before you submit.

## Open and test

1. Open `BankNetwork.pkt` and wait one to two minutes until the link lights are green.
2. Do the tests in the Question 2 and 3 tables and write what you see under "Observed". The first ping may lose a packet or two, so repeat it.
3. If a laptop has no address, set its IP configuration to Static and back to DHCP.
4. **File > Save As > YourID.pkt**.

Passwords: user `admin`, password and enable secret `Bank@348`.

To show redundancy: ping 172.31.61.130 from BR1-TELLER, shut `Gi0/0` on BR1-R, wait a minute, and ping again.

## Question 4: wireless troubleshooting

Open `BankNetwork_wireless_faults.pkt`.

1. **Problem 1:** the laptops use SSID "Default". On each, **Config > Wireless0**, set `BANK-STAFF` (LAP-HO-STAFF), `BANK-GUEST` (LAP-HO-GUEST) or `BANK-BR1` (LAP-BR1).
2. **Problem 3:** LAP-BR1 connects but gets 169.254.x.x, because Fa0/20 on BR1-SW is in VLAN 1. Set it to `switchport access vlan 40` and renew the address.
3. **Problem 2:** on an AP, **Config > Port 1**, choose WPA2-PSK and a pass phrase. The laptop drops until it has the same settings. Do this in `BankNetwork.pkt` too, because its Wi-Fi is still open.

## Done by hand

- **SSH:** keys cannot be stored in a generated file. On each device: `crypto key generate rsa` (1024), then `ip ssh version 2`.
- **SDN controller:** the address is set, but the web setup is not. Open `http://172.31.61.157` from HO-IT1.

## If the .pkt does not open

With an older Packet Tracer (such as 8.2), or if you get an error, build the network inside Packet Tracer instead:

1. Download `Builder.pts` from <https://github.com/kimmknight/PTBuilder>.
2. **Extensions > Scripting > Configure PT Script Modules > Add...**, choose it.
3. In a new empty file open **Extensions > Builder Code Editor**, paste all of `BankNetwork.ptbuilder.js`, and click **Run** once.
4. If it lists devices that need attention, paste `configs/<device>.txt` into their CLI.
5. With this method the laptops start on SSID "Default", so set their SSIDs as in Problem 1.
