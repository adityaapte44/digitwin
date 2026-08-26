"""STUB. No ROS2 runtime dependency is included in this slice — real plan:

A `ros2_bridge` node (rclpy) subscribes to the topics below on a real or
Gazebo-simulated robot and calls the same `twin_service.ingest_readings`
function the HTTP simulator uses today, translating each ROS2 message into
one or more `ReadingIn` entries against the matching SensorStream:

    /scan            (sensor_msgs/LaserScan)     -> lidar   SensorReading (value=min range, value_json=summary)
    /odom            (nav_msgs/Odometry)         -> encoder SensorReading (value_json={x,y,z,yaw})
    /imu             (sensor_msgs/Imu)           -> imu     SensorReading
    /battery_state   (sensor_msgs/BatteryState)  -> battery SensorReading
    /camera/image_raw (sensor_msgs/Image)        -> camera  SensorReading (frame -> S3, reference in value_json)

Isaac Sim / Gazebo compatibility follows from this same bridge: either
simulator publishes standard ROS2 topics, so no DigiTwin-side changes are
needed beyond running this bridge against them instead of (or alongside)
services/simulator.
"""

TOPIC_TO_SENSOR_TYPE = {
    "/scan": "lidar",
    "/odom": "encoder",
    "/imu": "imu",
    "/battery_state": "battery",
    "/camera/image_raw": "camera",
}
