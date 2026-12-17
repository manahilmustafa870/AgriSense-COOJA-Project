/* AgriSense - Central Agricultural Monitoring Gateway */

#include "contiki.h"
#include "net/routing/routing.h"
#include "net/netstack.h"
#include "net/ipv6/simple-udp.h"
#include "sys/log.h"

#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <inttypes.h>

/* Configure application logging */
#define LOG_MODULE "AgriGateway"
#define LOG_LEVEL LOG_LEVEL_INFO

/* UDP ports must match the sensor firmware */
#define UDP_CLIENT_PORT 8765
#define UDP_SERVER_PORT 5678

/* Agricultural project configuration */
#define SENSOR_COUNT 4
#define MOISTURE_THRESHOLD 30

/* Maximum time without receiving a reading */
#define SENSOR_TIMEOUT (90 * CLOCK_SECOND)

/* Check sensor availability every simulated second */
#define CHECK_INTERVAL CLOCK_SECOND

/* Possible sensor states */
#define SENSOR_UNKNOWN 0
#define SENSOR_ONLINE 1
#define SENSOR_OFFLINE 2

/* Gateway UDP connection */
static struct simple_udp_connection udp_conn;

/* Store the latest information about each sensor */
typedef struct {

  uint8_t moisture;
  uint32_t last_sequence;
  clock_time_t last_received;
  uint8_t state;

} sensor_record_t;

/* One record for each agricultural zone */
static sensor_record_t sensors[SENSOR_COUNT];

/* Define the gateway process */
PROCESS(gateway_process, "AgriSense Gateway");

/* Start automatically when the gateway boots */
AUTOSTART_PROCESSES(&gateway_process);


/* Function called whenever a UDP packet arrives */
static void
receive_sensor_data(struct simple_udp_connection *c,
                    const uip_ipaddr_t *sender_addr,
                    uint16_t sender_port,
                    const uip_ipaddr_t *receiver_addr,
                    uint16_t receiver_port,
                    const uint8_t *data,
                    uint16_t datalen)
{
  char message[64];
  char extra;
  unsigned int sensor_id;
  unsigned int moisture;
  uint32_t sequence;
  unsigned int index;
  char zone;

  /* Reject empty or oversized packets */
  if(datalen == 0 || datalen >= sizeof(message)) {
    LOG_INFO("ERROR: Invalid packet length\n");
    return;
  }

  /* Copy received bytes into a readable C string */
  memcpy(message, data, datalen);
  message[datalen] = '\0';

  /* Extract sensor ID, sequence and moisture */
  if(sscanf(message, "%u,%" SCNu32 ",%u%c",
            &sensor_id, &sequence,
            &moisture, &extra) != 3) {

    LOG_INFO("ERROR: Invalid packet format\n");
    return;
  }

  /* Validate sensor ID and moisture value */
  if(sensor_id < 2 || sensor_id > 5 ||
     moisture > 100 || sequence == 0) {

    LOG_INFO("ERROR: Invalid sensor data\n");
    return;
  }

  /* Convert sensor ID into array index and zone */
  index = sensor_id - 2;
  zone = 'A' + index;

  /* Ignore duplicate or older readings */
  if(sequence <= sensors[index].last_sequence) {

    LOG_INFO("DUPLICATE/OLD: ID=%u Seq=%"
             PRIu32 "\n",
             sensor_id, sequence);

    return;
  }

  /* Detect recovery of a previously unavailable sensor */
  if(sensors[index].state == SENSOR_OFFLINE) {

    LOG_INFO("RECOVERY: Zone %c is online again\n",
             zone);
  }

  /* Update the latest sensor information */
  sensors[index].moisture = moisture;
  sensors[index].last_sequence = sequence;
  sensors[index].last_received = clock_time();
  sensors[index].state = SENSOR_ONLINE;

  /* Record successful packet reception */
  LOG_INFO("RX: ID=%u Zone=%c Moisture=%u%% Seq=%"
           PRIu32 "\n",
           sensor_id, zone, moisture, sequence);

  /* Make an irrigation recommendation */
  if(moisture < MOISTURE_THRESHOLD) {

    LOG_INFO("ALERT: Zone %c - IRRIGATION REQUIRED\n",
             zone);

  } else {

    LOG_INFO("STATUS: Zone %c - MOISTURE SUFFICIENT\n",
             zone);
  }
}


/* Main gateway application */
PROCESS_THREAD(gateway_process, ev, data)
{
  static struct etimer check_timer;
  static unsigned int i;

  PROCESS_BEGIN();

  /* Initialize all sensor records */
  memset(sensors, 0, sizeof(sensors));

  /* Initially all zones have unknown conditions */
  for(i = 0; i < SENSOR_COUNT; i++) {

    sensors[i].last_received = clock_time();

    LOG_INFO("Zone %c - Awaiting first reading\n",
             'A' + i);
  }

  /* Establish this gateway as the RPL network root */
  NETSTACK_ROUTING.root_start();

  /* Register the UDP receiver */
  if(!simple_udp_register(&udp_conn,
                          UDP_SERVER_PORT,
                          NULL,
                          UDP_CLIENT_PORT,
                          receive_sensor_data)) {

    LOG_INFO("ERROR: UDP registration failed\n");
    PROCESS_EXIT();
  }

  LOG_INFO("AgriSense Gateway Started\n");
  LOG_INFO("Moisture Threshold: %u%%\n",
           MOISTURE_THRESHOLD);

  /* Start the availability checking timer */
  etimer_set(&check_timer, CHECK_INTERVAL);

  while(1) {

    PROCESS_WAIT_EVENT_UNTIL(
      etimer_expired(&check_timer)
    );

    /* Check all four agricultural sensor nodes */
    for(i = 0; i < SENSOR_COUNT; i++) {

      /* Has this sensor stopped reporting? */
      if(sensors[i].state != SENSOR_OFFLINE &&

         (clock_time() - sensors[i].last_received)
           >= SENSOR_TIMEOUT) {

        sensors[i].state = SENSOR_OFFLINE;

        LOG_INFO("WARNING: Zone %c SENSOR UNAVAILABLE\n",
                 'A' + i);

        LOG_INFO("Zone %c - Soil condition UNKNOWN\n",
                 'A' + i);
      }
    }

    /* Repeat availability checking */
    etimer_reset(&check_timer);
  }

  PROCESS_END();
}
