# Computer Networks - Week 2 (sample notes)

Sample notes written for the AskMyNotes demo (synthetic course material).

## Networks

A computer network is a group of devices connected so they can share data and resources. Networks are grouped by size: a local area network (LAN) covers a building, while a wide area network (WAN) covers cities or countries.

## The OSI Model

The OSI model is a reference model that splits network communication into seven layers. The seven layers of the OSI model are physical, data link, network, transport, session, presentation and application. Each layer only talks to the layer directly above and below it.

## TCP and UDP

TCP is a connection-oriented transport protocol that guarantees reliable, ordered delivery of data. TCP uses a three-way handshake to set up a connection and resends packets that are lost.

UDP is a connectionless transport protocol that sends packets without checking that they arrive. UDP is faster than TCP and is used for video calls, online games and live streaming, where speed matters more than perfect delivery.

## Addresses and Routing

An IP address is a unique number that identifies a device on a network. IPv4 addresses are 32 bits long, while IPv6 addresses are 128 bits long. DNS is a system that translates domain names such as example.com into IP addresses.

A router is a device that forwards packets between different networks. A switch is a device that connects devices within the same network and sends each frame only to the port it is meant for.

## Network Security

A firewall is a security system that filters network traffic using a set of rules. Encryption is the process of turning data into a code that only the intended receiver can read. HTTPS is HTTP with encryption, so data sent between a browser and a website cannot be read by others.
