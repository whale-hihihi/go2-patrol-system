#!/bin/bash
# Setup CycloneDDS 0.10.x environment for Go2 communication
# Use on VM (Ubuntu 22.04 + ROS2 Humble) connected to Go2 via ens33

echo "Setting up CycloneDDS 0.10.x for Go2 communication..."

# Source ROS2 Humble
source /opt/ros/humble/setup.bash

# Source our compiled CycloneDDS workspace (includes unitree_api + unitree_go)
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
source $SCRIPT_DIR/install/setup.bash

# Use CycloneDDS as RMW implementation
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

# Configure CycloneDDS to use the network interface connected to Go2
# ens33 = 192.168.123.200 (bridged to Go2 network)
export CYCLONEDDS_URI='<CycloneDDS><Domain><General><Interfaces>
                            <NetworkInterface name="ens33" priority="default" multicast="default" />
                        </Interfaces></General></Domain></CycloneDDS>'

# Set ROS domain ID (Go2 uses domain 0 by default)
export ROS_DOMAIN_ID=0

echo "RMW_IMPLEMENTATION=$RMW_IMPLEMENTATION"
echo "ROS_DOMAIN_ID=$ROS_DOMAIN_ID"
echo "Done. Run 'ros2 topic list' to check Go2 topics."
