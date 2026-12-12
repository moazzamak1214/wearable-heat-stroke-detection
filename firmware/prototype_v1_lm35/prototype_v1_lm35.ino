int tempPin = A0; // the output pin of LM35
int paltier = 11; // the pin where fan is
int vibrator = 8; // led pin
int temp;
int tempMin = 30; // the temperature to start the fan 0%
int tempMax = 60; // the maximum temperature when fan is at 100%
int paltiercoolent;

 
void setup() {
pinMode(paltier, OUTPUT);
pinMode(vibrator, OUTPUT);
pinMode(tempPin, INPUT);

}
 
void loop()
{
temp = readTemp(); // get the temperature
Serial.print( temp );
if(temp < tempMin) // if temp is lower than minimum temp
{
paltiercoolent = 0; // fan is not spinning
analogWrite(paltier, paltiercoolent);

digitalWrite(paltier, LOW);
}
if((temp >= tempMin) && (temp <= tempMax)) // if temperature is higher than minimum temp
{
paltiercoolent = temp;//map(temp, tempMin, tempMax, 0, 100); // the actual speed of fan//map(temp, tempMin, tempMax, 32, 255);
paltiercoolent=1.5*paltiercoolent;

analogWrite(paltier, paltiercoolent); // spin the fan at the fanSpeed speed
}
 
if(temp > tempMax) // if temp is higher than tempMax
{
digitalWrite(vibrator, HIGH); // turn on led
}
else // else turn of led
{
digitalWrite(vibrator, LOW);
}
 
}
 
int readTemp() { // get the temperature and convert it to celsius
temp = analogRead(tempPin);
return temp * 0.48828125;
}