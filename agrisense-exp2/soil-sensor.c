/* AgriSense - Smart Agricultural Soil Moisture Sensor */

#include "contiki.h"             // Contiki-NG operating system
#include "net/routing/routing.h" // Routing functionality
#include "net/netstack.h"        // Network protocol stack
#include "net/ipv6/simple-udp.h" // UDP communication
#include "sys/node-id.h"         // Device identification
#include "sys/log.h"             // Simulation output logs

#include <stdio.h>               // snprintf function
#include <string.h>              // strlen function
#include <stdint.h>              // Integer data types
#include <inttypes.h>            // Integer output formatting

/* Application logging configuration */
#define LOG_MODULE "AgriSensor"
#define LOG_LEVEL LOG_LEVEL_INFO

/* UDP communication ports */
#define UDP_CLIENT_PORT 8765
#define UDP_SERVER_PORT 5678

/* Time between consecutive sensor readings */
#define SEND_INTERVAL (30 * CLOCK_SECOND)

/* Allow the network to initialize */
#define WARMUP_TIME (60 * CLOCK_SECOND)

/* UDP connection for this sensor */
static struct simple_udp_connection udp_conn;

/* Initial soil moisture values for Zones A, B, C and D */
static const uint8_t moisture_values[] = {
  18, 45, 24, 65
};

/* Define the sensor application process */
PROCESS(soil_sensor_process, "AgriSense Soil Sensor");

/* Automatically start the process when the mote boots */
AUTOSTART_PROCESSES(&soil_sensor_process);

/* Main sensor application */
PROCESS_THREAD(soil_sensor_process, ev, data)
{
  /* Static variables preserve values between process events */
  static struct etimer periodic_timer;
  static uint32_t sequence = 0;
  static uint8_t moisture;
  static uint16_t sensor_id;
  static char zone;
  static char message[64];

  /* Stores the gateway's IPv6 address */
  uip_ipaddr_t gateway_address;

  PROCESS_BEGIN();

  /* Identify the current mote */
  sensor_id = node_id;

  /* Only mote IDs 2 to 5 are agricultural sensors */
  if(sensor_id < 2 || sensor_id > 5) {
    LOG_INFO("Invalid sensor ID: %u\n",
             (unsigned)sensor_id);
    PROCESS_EXIT();
  }

  /* Map mote ID to agricultural zone */
  zone = 'A' + (sensor_id - 2);

  /* Initialize UDP communication */
  simple_udp_register(&udp_conn,
                      UDP_CLIENT_PORT,
                      NULL,
                      UDP_SERVER_PORT,
                      NULL);

  LOG_INFO("Sensor %u initialized for Zone %c\n",
           (unsigned)sensor_id, zone);

  /* Warm-up plus staggered startup for each sensor */
  etimer_set(&periodic_timer,
             WARMUP_TIME +
             (sensor_id - 2) * 2 * CLOCK_SECOND);

  while(1) {

    /* Wait until the reporting timer expires */
    PROCESS_WAIT_EVENT_UNTIL(
      etimer_expired(&periodic_timer)
    );

    /* Select the simulated reading for this zone */
    moisture = moisture_values[sensor_id - 2];

    /* Increment the reading sequence number */
    sequence++;
/* Experiment 2: Dynamic soil moisture */

static const uint8_t zone_a[] = {
  18, 25, 35, 40, 45
};

static const uint8_t zone_b[] = {
  45, 38, 32, 27, 22
};

/* Select moisture according to reading number */
uint32_t stage = sequence <= 5 ? sequence - 1 : 4;

/* Zone A: moisture increases after irrigation */
if(sensor_id == 2) {
  moisture = zone_a[stage];
}

/* Zone B: moisture gradually decreases */
else if(sensor_id == 3) {
  moisture = zone_b[stage];
}

/* Zones C and D retain their original readings */

    /* Record every generated reading */
    LOG_INFO("SAMPLE: ID=%u Zone=%c Moisture=%u%% Seq=%"
             PRIu32 "\n",
             (unsigned)sensor_id,
             zone,
             (unsigned)moisture,
             sequence);

    /* Check whether the RPL gateway is reachable */
    if(NETSTACK_ROUTING.node_is_reachable() &&
       NETSTACK_ROUTING.get_root_ipaddr(
         &gateway_address)) {

      /* Create the UDP message: ID,Sequence,Moisture */
      snprintf(message, sizeof(message),
               "%u,%" PRIu32 ",%u",
               (unsigned)sensor_id,
               sequence,
               (unsigned)moisture);

      /* Record the application transmission attempt */
      LOG_INFO("TX: %s\n", message);

      /* Send the reading to the central gateway */
      simple_udp_sendto(&udp_conn,
                        message,
                        strlen(message),
                        &gateway_address);

    } else {

      /* Record readings that cannot be transmitted */
      LOG_INFO("SKIPPED: Zone=%c Seq=%" PRIu32
               " Gateway unreachable\n",
               zone, sequence);
    }

    /* Schedule the next soil moisture reading */
    etimer_set(&periodic_timer, SEND_INTERVAL);
  }

  PROCESS_END();
}
