#!/bin/bash
set -e

# 1. Flush existing rules
iptables -F
iptables -X
iptables -t nat -F
iptables -t mangle -F
netfilter-persistent flush

# 2. Rewrite iptables rules
cat <<EOF > /etc/iptables/rules.v4
*filter
:INPUT DROP [0:0]
:FORWARD DROP [0:0]
:OUTPUT DROP [0:0]
:DOCKER-USER - [0:0]

# Already established connections
-A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
-A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
-A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
-A INPUT -i lo -j ACCEPT
-A OUTPUT -o lo -j ACCEPT

#  VPN (WireGuard)
-A INPUT -p udp --dport 51820 -j ACCEPT
-A INPUT -i wg0 -j ACCEPT
-A OUTPUT -o wg0 -j ACCEPT

# Incoming
-A INPUT -p tcp --dport 22 -j ACCEPT

# Outgoing
-A OUTPUT -p udp --dport 53 -j ACCEPT
-A OUTPUT -p tcp --dport 53 -j ACCEPT
-A OUTPUT -p tcp --dport 80 -j ACCEPT
-A OUTPUT -p tcp --dport 443 -j ACCEPT
-A OUTPUT -p udp --dport 123 -j ACCEPT
-A OUTPUT -p tcp --dport 22 -j ACCEPT

# Docker rules
-A DOCKER-USER -p tcp -m multiport --dports 80,443 -m conntrack --ctstate NEW -j LOG --log-prefix "WEB_ACCESS: " --log-level 6
-A DOCKER-USER -p tcp -m multiport --dports 80,443 -j ACCEPT

# Docker bridge networks
-A DOCKER-USER -i br+ -j ACCEPT
-A DOCKER-USER -o br+ -j ACCEPT
-A DOCKER-USER -i docker0 -j ACCEPT
-A DOCKER-USER -o docker0 -j ACCEPT

# Log and drop all other traffic
-A INPUT -m limit --limit 5/min -j LOG --log-prefix "INPUT_DROP: " --log-level 6
-A OUTPUT -m limit --limit 5/min -j LOG --log-prefix "OUTPUT_DROP: " --log-level 6
-A DOCKER-USER -m limit --limit 5/min -j LOG --log-prefix "DOCKER_DROP: " --log-level 6
-A DOCKER-USER -j DROP

COMMIT
EOF

# 4. Apply rules
netfilter-persistent reload
echo "Firewall rules successfully updated and loaded."
