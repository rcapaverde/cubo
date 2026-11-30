#include "Arduino.h"
#include "Wire.h"
#include "INA226.h"

const int8_t MPU_DATA[] = {4, 5, 6, 7, A3, A2, A1, A0};
const int8_t MPU_ADDR[] = {8, 9, 10, 11};
const int8_t MPU_WRITE = 12;
const int8_t MPU_READ = 13;

const int8_t MPU_ADDR_STATUS = 0x06;
const int8_t MPU_ADDR_CONSOLE = 0x07;

const int8_t MCU_STATE_ERROR = 0x40;
const int8_t MCU_STATE_RUN = 0x80;
const int8_t MCU_STATE_POWER_A = 0x01;
const int8_t MCU_STATE_POWER_B = 0x02;
const int8_t MCU_STATE_POWER_C = 0x04;

const int8_t MPU_ADDR_DIR[] = {0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D};
const int8_t MPU_ADDR_DATA[] = {0x00, 0x01, 0x02, 0x03, 0x04, 0x05};

bool ina_ok = false;

INA226 INA(0x40);

uint8_t multiplex_read(uint8_t address)
{
    for (int iAddr = 0; iAddr < 4; iAddr++)
        digitalWrite(MPU_ADDR[iAddr], (address >> iAddr) & 0x01);

    for (int iData = 0; iData < 8; iData++)
        pinMode(MPU_DATA[iData], INPUT);

    digitalWrite(MPU_READ, LOW);
    delayMicroseconds(1);

    uint8_t data = 0;
    for (int iData = 0; iData < 8; iData++)
    {
        if (digitalRead(MPU_DATA[iData]))
            data |= (1 << iData);
    }

    digitalWrite(MPU_READ, HIGH);

    return data;
}

void multiplex_write(uint8_t address, uint8_t data)
{
    for (int iAddr = 0; iAddr < 4; iAddr++)
        digitalWrite(MPU_ADDR[iAddr], (address >> iAddr) & 0x01);

    for (int iData = 0; iData < 8; iData++)
    {
        pinMode(MPU_DATA[iData], OUTPUT);
        digitalWrite(MPU_DATA[iData], (data >> iData) & 0x01);
    }

    digitalWrite(MPU_WRITE, LOW);
    delayMicroseconds(1);
    digitalWrite(MPU_WRITE, HIGH);
}

void LCD_write_nibble(uint8_t rs, uint8_t byte)
{
    uint8_t lcd = byte & 0x0F | (rs ? 0x40 : 0x00);

    multiplex_write(MPU_ADDR_CONSOLE, lcd);
    delayMicroseconds(1);    
    multiplex_write(MPU_ADDR_CONSOLE, lcd | 0x80);
    delayMicroseconds(1);    
    multiplex_write(MPU_ADDR_CONSOLE, lcd);
    delayMicroseconds(100);
}

void LCD_write(uint8_t rs, uint8_t byte)
{
    LCD_write_nibble(rs, byte >> 4);
    LCD_write_nibble(rs, byte & 0x0F);
}

void LCD_write_register(uint8_t byte)
{
    LCD_write(0, byte);
    delay(1);
}

void LCD_write_char(uint8_t byte)
{
    LCD_write(1, byte);
    delayMicroseconds(100);
}

void LCD_clear()
{
    LCD_write_register(0x01);  
    delay(2);
}

void LCD_clear_line(int line)
{
    LCD_setpos(line, 0);
    char clear_line[17];
    memset(clear_line, ' ', 16);
    clear_line[16] = '\0';
    LCD_print(clear_line);
    LCD_setpos(line, 0);
}

void LCD_blink()
{
    LCD_write_register(0x0D);   
}

void LCD_noblink()
{
    LCD_write_register(0x0C);   
}

void LCD_setpos(uint8_t row, uint8_t col)
{
    LCD_write_register(0x80 | (col + row * 0x40));   
}

void LCD_print(const char *str)
{
    while (*str)
    {
        LCD_write_char(*str);
        str++;
    }
}

void LCD_print(int num)
{
    char buffer[12];
    itoa(num, buffer, 10);
    LCD_print(buffer);
}

void LCD_print(float num)
{
    char buffer[12];
    dtostrf(num, 0, 2, buffer);
    LCD_print(buffer);
}

void LCD_print(float num, int width, int precision)
{
    char buffer[12];
    dtostrf(num, width, precision, buffer);
    LCD_print(buffer);
}

void LCD_init()
{
    int increment_decrement = 1;    // 1 = increment, 0 = decrement
    int display_on_off = 1;        // 1 = display on, 0 = display off
    int shift_display = 0;          // 1 = shift, 0 = no shift
    int cursor = 0;
    int blink = 0;
    int data_length = 0; // 0 = 4 bits, 1 = 8 bits
    int number_of_lines = 1; // 0 = 1 line, 1 = 2 lines
    int font = 0; // 0 = 5x8 dots, 1 = 5x10 dots

    // Wait for more than 15 ms after VCC rises to 4.5 V
    delay(50);

    // Function set (Interface is 8 bits long.)
    // Wait for more than 4.1 ms
    LCD_write_nibble(0, 0x03);
    delayMicroseconds(4500);

    // Function set (Interface is 8 bits long.)
    LCD_write_nibble(0, 0x03);
    delayMicroseconds(4500);

    // Function set (Interface is 4 bits long.)
    LCD_write_nibble(0, 0x03);
    delayMicroseconds(150);

    LCD_write_nibble(0, 0x02);

    // Function set
    // Sets interface data length (DL), number of display lines (N), and character font (F).
    LCD_write_register(0x20 | (data_length << 4) | (number_of_lines << 3) | (font << 2));

    // Display on/off control
    // Sets entire display (D) on/off, cursor on/off (C), and blinking of cursor position character (B).
    LCD_write_register(0x08 | (display_on_off << 2) | (cursor << 1) | blink);

    // Entry mode set
    // Sets cursor move direction (I/D) and specifies to shift the display (S).
    LCD_write_register(0x04 | (increment_decrement << 1) | shift_display);

    // Clear display
    // Clears entire display and sets DDRAM address 0 in address counter
    LCD_write_register(0x01);
    delay(2);
}

uint8_t current_testbench_dir[6];
uint8_t current_testbench_write_data[6];
uint8_t current_testbench_read_data[6];
uint8_t new_testbench_dir[6];
uint8_t new_testbench_write_data[6];
uint8_t checkpoint_testbench_dir[6];
uint8_t checkpoint_testbench_write_data[6];

void testbench_save_checkpoint(void)
{
    memcpy(checkpoint_testbench_dir, new_testbench_dir, sizeof(checkpoint_testbench_dir));
    memcpy(checkpoint_testbench_write_data, new_testbench_write_data, sizeof(checkpoint_testbench_write_data));
}

void testbench_restore_checkpoint()
{
    memcpy(new_testbench_dir, checkpoint_testbench_dir, sizeof(new_testbench_dir));
    memcpy(new_testbench_write_data, checkpoint_testbench_write_data, sizeof(new_testbench_write_data));
}

void testbench_init(void)
{
    memset(new_testbench_dir, 0xFF, sizeof(new_testbench_dir));
    memset(new_testbench_write_data, 0x00, sizeof(new_testbench_write_data));
    memset(current_testbench_dir, 0xFF, sizeof(current_testbench_dir));
    memset(current_testbench_write_data, 0x00, sizeof(current_testbench_write_data));

    for (int iByte = 0; iByte < 6; iByte++)
    {
        multiplex_write(MPU_ADDR_DIR[iByte], new_testbench_dir[iByte]);
        multiplex_write(MPU_ADDR_DATA[iByte], new_testbench_write_data[iByte]);
    }

    testbench_read();
}

void testbench_bit_dir(uint8_t bit, uint8_t dir)
{
    if (bit >= 48)
        return;

    uint8_t bit_mask = 1 << (bit % 8);
    uint8_t byte_index = bit >> 3;
    if (dir)
        new_testbench_dir[byte_index] &= ~bit_mask;
    else
        new_testbench_dir[byte_index] |= bit_mask;
}

void testbench_bit_set(uint8_t bit, uint8_t data)
{
    if (bit >= 48)
        return;

    uint8_t bit_mask = 1 << (bit % 8);
    uint8_t byte_index = bit >> 3;
    if (data)
        new_testbench_write_data[byte_index] |= bit_mask;
    else
        new_testbench_write_data[byte_index] &= ~bit_mask;
}

uint8_t testbench_bit_get(uint8_t bit)
{
    if (bit >= 48)
        return 0;

    uint8_t bit_mask = 1 << (bit % 8);
    uint8_t byte_index = bit >> 3;
    return (current_testbench_read_data[byte_index] & bit_mask) ? 1 : 0;
}

void testbench_write(void)
{
    for (int iByte = 0; iByte < 6; iByte++)
    {
        if (current_testbench_dir[iByte] != new_testbench_dir[iByte])
        {
            multiplex_write(MPU_ADDR_DIR[iByte], new_testbench_dir[iByte]);
            current_testbench_dir[iByte] = new_testbench_dir[iByte];
        }

        if (current_testbench_write_data[iByte] != new_testbench_write_data[iByte])
        {
            multiplex_write(MPU_ADDR_DATA[iByte], new_testbench_write_data[iByte]);
            current_testbench_write_data[iByte] = new_testbench_write_data[iByte];
        }
    }
}

void testbench_read(void)
{
    for (int iByte = 0; iByte < 6; iByte++)
        current_testbench_read_data[iByte] = multiplex_read(MPU_ADDR_DATA[iByte]);
}

int console_read()
{
    static int last_button = 0;
    int button = (~multiplex_read(MPU_ADDR_CONSOLE)) & 0x0F;
    int pressed = button & (~last_button);
    last_button = button;
    return pressed;
}

bool internal_autotest()
{
    bool result = ina_ok;

    multiplex_write(MPU_ADDR_STATUS, MCU_STATE_RUN | MCU_STATE_ERROR);
    delay(200);

    multiplex_write(MPU_ADDR_STATUS, MCU_STATE_RUN | MCU_STATE_POWER_B);
    delay(200);

    multiplex_write(MPU_ADDR_STATUS, MCU_STATE_RUN | MCU_STATE_POWER_A);
    delay(200);

    multiplex_write(MPU_ADDR_STATUS, MCU_STATE_RUN | MCU_STATE_POWER_C);
    delay(200);

    multiplex_write(MPU_ADDR_STATUS, 0x00);

    if (!ina_ok)
    {
        if (!INA.isConnected())
            result = false;
    }

    return result;
}

bool internal_ammeter_init()
{
    if (!INA.begin())
        return false;

    float shunt = 0.1;
    float current_LSB_mA = 0.1;
    float current_zero_offset_mA = 0;
    uint16_t bus_V_scaling_e4 = 9433;

    INA.configure(shunt, current_LSB_mA, current_zero_offset_mA, bus_V_scaling_e4);

    return INA.isConnected();
}

void run_turn_off_power(bool run_led, bool error_led)
{
    multiplex_write(MPU_ADDR_STATUS, (run_led ? MCU_STATE_RUN : 0x00) | (error_led ? MCU_STATE_ERROR : 0x00));

    // coloca todos os canais da testbench em modo de leitura
    for (int iMultiplex = 0; iMultiplex < 6; iMultiplex++)
        multiplex_write(MPU_ADDR_DIR[iMultiplex], 0xFF);
}

int get_int(char *buffer, int *len)
{
    char temp[4];
    *len = 0;

    while (*buffer >= '0' && *buffer <= '9')
    {
        temp[*len] = *buffer;
        (*len)++;
        buffer++;
        if (*len > 2)
            return -1;
    }

    temp[*len] = '\0';
    return strtol(temp, NULL, 10);
}

int processar_sinal(char *buffer)
{
    int result = 0;

    // salva o estado atual, antes de qualquer alteração
    // isso é necessário para voltar atrás em caso de erro
    testbench_save_checkpoint();

    char *buffer_read = buffer;
    bool read_bits = false;

    // seta e reseta os bits solicitados
    while (*buffer)
    {
        int len;
        int bit = get_int(buffer + 1, &len);
        if (bit < 0 || bit >= 48)
        {
            result = 4;
            break;
        }

        if (*buffer == 'b')
            testbench_bit_set(bit, 0);

        else if (*buffer == 'B')
            testbench_bit_set(bit, 1);

        else if (*buffer == 'i')
            testbench_bit_dir(bit, INPUT);

        else if (*buffer == 'o')
            testbench_bit_dir(bit, OUTPUT);

        else if (*buffer == 'r')
            read_bits = true;
    
        else
            result = 5;
        
        buffer += len + 1;
    }

    if (result != 0)
    {
        testbench_restore_checkpoint();
        return result;
    }

    if (read_bits)
        testbench_read();

    testbench_write();

    buffer = buffer_read;

    // lê os bits solicitados
    if (read_bits)
    {
        while (*buffer)
        {
            // validação de sintaxe já foi feita
            int len;
            int bit = get_int(buffer + 1, &len);

            if (*buffer == 'r')
            {
                int data = testbench_bit_get(bit);
                Serial.print(data ? "B" : "b");
                Serial.print(bit);
            }
            
            buffer += len + 1;
        }

        Serial.println();
    }

    return 0;
}

void processar_comando(char *buffer)
{
    if (buffer[0] == 'a')
    {
        if (strlen(buffer) == 1)
        {
            multiplex_write(MPU_ADDR_STATUS, 0x00);
            Serial.println("+OK");
            return;
        }

        else if (strlen(buffer) == 2 && buffer[1] >= '0' && buffer[1] <= '2')
        {
            multiplex_write(MPU_ADDR_STATUS, 1 << (buffer[1] - '0'));
            Serial.println("+OK");
            return;
        }

        Serial.println("+ERR:2");
        return;
    }

    if (buffer[0] == 'm')
    {
        if (strlen(buffer) != 1)
        {
            Serial.println("+ERR:2");
            return;
        }

        float current = INA.getCurrent();
        float busVoltage = INA.getBusVoltage();

        Serial.print("+OK:");
        Serial.print(current * 1000.0, 1);
        Serial.print("A");
        Serial.print(busVoltage, 1);
        Serial.println("V");

        return;
    }

    if (buffer[0] == 'z')
    {
        if (strlen(buffer) != 1)
        {
            Serial.println("+ERR:2");
            return;
        }

        testbench_init();
        Serial.println("+OK");
        return;
    }

    if (buffer[0] == 'b' || buffer[0] == 'B' || buffer[0] == 'i' || buffer[0] == 'o' || buffer[0] == 'r')
    {
        int result = processar_sinal(buffer);
        if (result == 0)
        {
            Serial.println("+OK");
        }
        else
        {
            Serial.print("+ERR:");
            Serial.println(result);
        }
        return;
    }
    
    Serial.println("+ERR:3");
}

void setup() 
{
    Serial.begin(115200);

    for (int iAddr = 0; iAddr < 4; iAddr++)
        pinMode(MPU_ADDR[iAddr], OUTPUT);

    pinMode(MPU_WRITE, OUTPUT);
    pinMode(MPU_READ, OUTPUT);

    digitalWrite(MPU_WRITE, HIGH);
    digitalWrite(MPU_READ, HIGH);

    // coloca todos os canais da testbench em modo de leitura
    run_turn_off_power(false, false);

    LCD_init();
    LCD_blink();
    LCD_clear();
    LCD_print("wait...");

    Wire.begin();
    ina_ok = internal_ammeter_init();

    internal_autotest();
}

void loop() 
{
    LCD_noblink();
    LCD_clear();
    LCD_print("TESTBENCH");

    int show_data = 0;
    char buffer[128];
    int iBuffer = 0;

    testbench_init();

    while (true)
    {
        if (show_data == 0)
        {
            float current = INA.getCurrent();
            float busVoltage = INA.getBusVoltage();

            LCD_setpos(1, 0);

            LCD_print(current * 1000.0, 1, 1);
            LCD_print("mA ");

            LCD_print(busVoltage, 1, 1);
            LCD_print("V ");
        }

        while (Serial.available() > 0)
        {
            Serial.readBytes(&buffer[iBuffer], 1);
            
            if (iBuffer == 0)
            {
                if (buffer[iBuffer] != 0x0D && buffer[iBuffer] != 0x0A && buffer[iBuffer] != 0x20)
                    iBuffer++;
            }
            
            else if (buffer[iBuffer] == 0x0D || buffer[iBuffer] == 0x0A || buffer[iBuffer] == 0x00)
            {
                buffer[iBuffer] = '\0';
                processar_comando(buffer);
                iBuffer = 0;
            }

            else if (iBuffer + 1 >= sizeof(buffer))
            {
                Serial.println("+ERR:1");
                iBuffer = 0;
            }

            else
            {
                iBuffer++;
            }
        }

        delay(1);
        show_data++;
        if (show_data > 500)
            show_data = 0;
    }
}
